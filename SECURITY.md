# Kuntien AI-rekisteri — Tietoturva

Versio: 1.0.0 | Päivitetty: 2026-03-19

## Yleiskatsaus

Kuntien AI-rekisteri käsittelee julkishallinnon tekoälyjärjestelmien rekisteröintitietoja,
FRIA-perusoikeusarviointeja (EU AI Act Art. 27) ja riskiluokitteluja. Tietosisältö on
pääosin julkista (algoritmirekisteri Art. 49), mutta järjestelmään tallennetaan myös
organisaation sisäisiä arviointidokumentteja ja henkilötietoja (käyttäjätilit).

Tietoturva on suunniteltu kolmen viitekehyksen mukaan:

- **EU AI Act (2024/1689)** — Art. 12 (lokikirjanpito), Art. 17 (laadunhallintajärjestelmä),
  Art. 27 (FRIA), Art. 49 (rekisteröinti)
- **GDPR (2016/679)** — Art. 25 (sisäänrakennettu tietosuoja), Art. 32 (tekniset suojatoimet)
- **Tietosuojalaki (1050/2018)** — kansalliset täydennykset
- **Laki digitaalisten palvelujen tarjoamisesta (306/2019)** — saavutettavuus ja tietoturva

---

## Autentikointi

### JWT-tokenit

Toteutus: `backend/auth.py`, `backend/routers/auth_router.py`

- Algoritmi: HS256 (HMAC-SHA256)
- Voimassaoloaika: 8 tuntia (480 minuuttia, `AIR_JWT_EXPIRE_MINUTES`)
- Payload: `sub` (user_id), `username`, `role`, `org_id`, `exp`
- Salaisuus: `AIR_JWT_SECRET` — PAKOLLINEN asettaa tuotannossa, oletusarvo
  `"change-me-in-production"` estää käynnistymisen kun `AIR_RELOAD=false`
- Tarkistus käynnistyksessä (`backend/app.py` rivi 61–68): jos salaisuus on
  oletusarvo ja `reload=false`, sovellus kaatuu `RuntimeError`-poikkeuksella

```python
# Esimerkki: JWT-salaisuuden generointi
openssl rand -hex 32
```

### Salasanan hajautus

- Algoritmi: PBKDF2-SHA256, 260 000 iteraatiota
- Suola: 16 tavua satunnainen (`secrets.token_hex(16)`)
- Tallennusmuoto: `"<salt_hex>$<dk_hex>"` — salaisuus ei tallennu selväkielisenä
- Vertailu: `secrets.compare_digest()` ajoitushyökkäysten estämiseksi
- Kirjasto: standardikirjasto `hashlib` — ei `passlib`-riippuvuutta (Python 3.14 -yhteensopivuus)

### Rate limiting kirjautumisessa

Toteutus: `backend/routers/auth_router.py` rivit 20–32

- Raja: 5 epäonnistunutta yritystä / 5 minuuttia per IP-osoite
- Mekanismi: muistissa oleva liukuva ikkuna (`_login_attempts` dict)
- Vastauskoodi ylityksestä: HTTP 429
- Huomio: palvelimen uudelleenkäynnistys nollaa laskurin — tuotannossa harkitse
  Redis-pohjaista rate limiteriä jos usean instanssin käyttö

### API-avaimet

Toteutus: `backend/services/api_keys.py`, `backend/auth.py` rivit 83–104

- Formaatti: `air_<48 hex-merkkiä>` (24 satunnaista tavua)
- Etuliite kantaan: `air_<12 merkkiä>` — tunnistamiseen ilman koko avainta
- Tallennus: SHA256-hajautusarvo kantaan, **koko avain näytetään vain luontihetkellä**
- Todennus: `X-API-Key` HTTP-header
- Scopet: `read:systems`, `write:systems`, `read:fria`, `write:fria`,
  `read:export`, `read:reports`
- Viimeinen käyttöaika kirjataan jokaisen pyyntökierroksen yhteydessä

---

## Valtuutus

### Roolit

| Rooli | Kuvaus | Käyttöoikeudet |
|-------|--------|----------------|
| `admin` | Järjestelmänvalvoja | Kaikki toiminnot, käyttäjähallinta, asetukset |
| `user` | Peruskäyttäjä | Luku ja kirjoitus, ei käyttäjähallintaa |
| `api` | API-avain | Vain avaimeen määritetyt scopet |

Toteutus: `require_admin` dependency (`backend/auth.py` rivi 123) ja
`require_scope(scope)` factory (`backend/auth.py` rivi 133).

### Endpointit ja vaadittavat oikeudet

| Endpoint | Vaatii |
|----------|--------|
| `POST /api/auth/users` | admin |
| `GET /api/auth/users` | admin |
| `POST /api/systems` | kirjautunut |
| `PUT /api/systems/{id}` | kirjautunut |
| `DELETE /api/systems/{id}` | kirjautunut |
| `GET /api/audit` | admin |
| `GET /api/settings/api-keys` | admin |
| `DELETE /api/attachments/{id}` | admin |
| `GET /api/public/register` | julkinen |
| `POST /api/public/register/{id}/feedback` | julkinen |

### Organisaatioeristys

Kaikki tietokantakyselyt sisältävät `org_id`-suodatuksen — käyttäjä ei voi
lukea tai muokata toisen organisaation tietoja. Liitetiedostot on organisoitu
hakemistoon `data/attachments/{org_id}/` ja lataustoiminto tarkistaa
`record["org_id"] != current_user["org_id"]` ennen palautusta
(`backend/routers/attachments_router.py` rivi 172).

---

## Syötevalidointi ja XSS-suojaus

Toteutus: `backend/models.py`

### HTML-sanitointi

Funktio `_strip_html(v)` (rivi 9–13) poistaa kaikki HTML-tagit regex-poistolla
`re.sub(r"<[^>]+>", "", v)` ennen tallennusta. Sanitointi on käytössä kaikissa
vapaamuotoisissa tekstikentissä:

- `SystemCreate`/`SystemUpdate`: `name`, `description`, `purpose`, `department`,
  `transparency_info`, `responsible_person`, `vendor`, `human_oversight`,
  `legal_basis`, `impact_assessment`
- `FRIACreate`: `system_name`, `system_description`, `assessor`
- `FeedbackCreate`: `message`

### Kentän pituusrajoitukset

- Nimi: max 200 merkkiä
- Kuvaus: max 5 000 merkkiä
- Tarkoitus: max 2 000 merkkiä
- Kansalaispalaute: min 10, max 2 000 merkkiä

### Enum-validointi

Luetteloarvot validoidaan eksplisiittisesti Pydantic `@field_validator`-koristelijoilla:

- `risk_level`: `prohibited | high | limited | minimal`
- `status`: `active | planned | retired`
- `role`: `admin | user`
- `feedback_type`: `question | concern | suggestion | complaint`

### SQL-injektiosuojaus

Kaikki tietokantakyselyt käyttävät aiosqlite-parametrisoituja kyselyjä (`?`-paikkamerkki),
ei merkkijonojen muodostusta. Esimerkki `backend/services/audit.py` rivi 46:

```python
await db.execute(
    "INSERT INTO audit_log ... VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
    (new_id(), org_id, user_id, ...)
)
```

### Päivämäärävalidointi

`ReminderCreate.due_date` validoidaan regex-tarkistuksella: `r"^\d{4}-\d{2}-\d{2}$"`
(`backend/models.py` rivi 373–378).

---

## Tiedostolatauksien turvallisuus

Toteutus: `backend/routers/attachments_router.py`

### Sallitut tiedostotyypit

| MIME-tyyppi | Pääte |
|-------------|-------|
| `application/pdf` | `.pdf` |
| `application/vnd.openxmlformats-officedocument.wordprocessingml.document` | `.docx` |
| `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` | `.xlsx` |
| `image/png` | `.png` |
| `image/jpeg` | `.jpg`, `.jpeg` |

Suojaukset:

1. **MIME-tyypin tarkistus** — hylätään HTTP 415 jos ei sallittu
2. **Tiedostopäätteen tarkistus** — varmuustarkistus MIME-väärentämistä vastaan
3. **Kokorajoitus** — max 10 Mt (`MAX_SIZE = 10 * 1024 * 1024`), HTTP 413 ylityksestä
4. **Tyhjien tiedostojen esto** — HTTP 400 jos sisältö 0 tavua
5. **Turvallinen tiedostonimi** — `_safe_filename()` korvaa alkuperäisen nimen
   UUID-pohjaisella nimellä (`{attachment_id}{ext}`), estää path traversal -hyökkäykset
6. **Organisaatiohakemistot** — tiedostot tallennetaan `data/attachments/{org_id}/`
7. **Latausvaltuutus** — `org_id`-vertailu ennen tiedoston palauttamista

---

## Webhook-turvallisuus

Toteutus: `backend/services/webhook_service.py`

- Allekirjoitus: HMAC-SHA256, `X-Webhook-Signature` header
- Webhook-salaisuus tallennetaan tietokantaan (per-webhook)
- Timeout: 10 sekuntia per pyyntö (httpx-parametri)
- Epäonnistuneet lähetykset kirjataan `failure_count`-laskuriin
- Tuetut tapahtumat: `system.created`, `system.updated`, `system.deleted`,
  `fria.created`, `fria.completed`, `fria.approved`, `deadline.approaching`
- Vastaanottajan vahvistus: vastaanottaja voi tarkistaa allekirjoituksen
  laskemalla `HMAC-SHA256(secret, body)` ja vertaamalla headeriin

**Huomio tuotannossa:** webhook-URL:it pitää rajoittaa organisaation
käytäntöjen mukaisiin kohteisiin. Harkitse URL-whitelist-validointia
tulevissa versioissa.

---

## HTTP-turvaotsikot

**Nykyinen tila:** FastAPI/uvicorn ei oletuksena aseta turvaotsikoita.
Suositellaan reverse proxyn (nginx/Caddy) kautta asetettaviksi.

Suositellut otsikot nginx-konfiguraatiossa:

```nginx
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "DENY" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:;" always;
add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;
```

Katso täysi konfigurointiohje: `docs/DEPLOYMENT-SECURITY.md`.

---

## CORS-konfigurointi

Toteutus: `backend/app.py` rivit 99–112

Kehitysympäristössä sallitaan `localhost:3000`, `localhost:5173`, `localhost:8080`.

**Tuotannossa CORS-originin asettaminen `AIR_CORS_ORIGINS`-muuttujalla on pakollista.**
Tämä vaatii konfigurointia `app.py`:ssä — oletustoteutus sallii vain
kehitysoriginit. Lisää tuotannossa:

```python
import os
cors_origins = os.getenv("AIR_CORS_ORIGINS", "").split(",")
```

---

## Tietokanta

- Moottori: SQLite (aiosqlite)
- Polku: `AIR_DATABASE_PATH` (oletus: `data/kuntien-ai-rekisteri.db`)
- Suojaus: tiedostojärjestelmän käyttöoikeudet (`chmod 600 data.db`)
- Varmuuskopiointi: ei sisäänrakennettua — katso `docs/DEPLOYMENT-SECURITY.md`
- Salasanat: PBKDF2-SHA256-hajautettu, ei selväkielisinä
- API-avaimet: SHA256-hajautettu, ei selväkielisinä
- Webhook-salaisuudet: tallennetaan selväkielisinä — harkitse salaamista
  tulevissa versioissa

---

## Lokitus ja auditointi

Toteutus: `backend/services/audit.py`

### Mitä kirjataan

Kaikki merkittävät toimenpiteet kirjataan `audit_log`-tauluun:

| Toimenpide | `entity_type` | `action` |
|------------|---------------|----------|
| Kirjautuminen | `user` | `login` |
| Käyttäjän luonti | `user` | `create` |
| Järjestelmän luonti | `system` | `create` |
| Järjestelmän muokkaus | `system` | `update` |
| FRIA:n luonti | `fria` | `create` |
| FRIA:n hyväksyntä | `fria` | `approve` |
| Asetus-muutokset | `settings` | `update` |

### Kirjatut kentät

```
id, org_id, user_id, username, entity_type, entity_id,
action, changes (JSON), ip_address, timestamp (ISO 8601)
```

Muutosdata (`changes`) sisältää ennen/jälkeen-vertailun muutetuille kentille.
IP-osoite kirjataan kaikista kirjautumisista.

### EU AI Act -vaatimustenmukaisuus

Auditointi toteuttaa EU AI Act Art. 12 (lokirekisterit) vaatimuksia:
lokikirjaukset ovat organisaatiokohtaisia, kaikki muutokset jäljitettävissä
käyttäjään ja ajankohtaan. Katso myös Art. 17 (laadunhallintajärjestelmä).

### Haun rajat

Audit-haku: max 500 riviä per pyyntö (`limit = max(1, min(limit, 500))`).
Suodattimet: `entity_type`, `entity_id`. Vaatii admin-roolin.

---

## Julkiset endpointit

`/api/public/register` ja `/api/public/register/{id}/feedback` ovat julkisia
(ei kirjautumista) — algoritmirekisterin kansalaistransparenssi (EU AI Act Art. 49).

Julkinen `PublicSystemOut`-malli (`backend/models.py` rivi 212) ei sisällä
sisäisiä hallintakenttiä. Kansalaispalautteet (`FeedbackCreate`) HTML-sanitoidaan
ja pituusrajoitetaan.

---

## Terveyspiste

`GET /health` palauttaa sovelluksen tilan ja tietokannan olemassaolon.
Se ei paljasta salaisuuksia tai käyttäjätietoja, mutta paljastaa tietokantapolun.
Tuotannossa harkitse terveyspiste palomuurin taakse tai vastauksen rajoittamista.

---

## Swagger UI / API-dokumentaatio

Oletuksena Swagger UI on käytössä `/docs`-polussa. **Tuotannossa suositellaan
poistamaan käytöstä** asettamalla `docs_url=None` tai suojaamalla nginx:llä:

```nginx
location /docs { deny all; }
location /redoc { deny all; }
location /openapi.json { deny all; }
```

Tulevissa versioissa suositellaan `AIR_DOCS_ENABLED=false`-konfiguraatiota.

---

## Haavoittuvuuksien raportointi

Vastuullinen haavoittuvuusilmoittaminen (Responsible Disclosure):

1. **Älä julkaise haavoittuvuutta ennen korjausta**
2. Ilmoita haavoittuvuus sähköpostilla projektin ylläpitäjälle
3. Anna yksityiskohtainen kuvaus: haavoittuvuuden tyyppi, vaikutus, toistamisohjeet
4. Ylläpitäjä vastaa 5 arkipäivän sisällä
5. Korjausaikataulu sovitaan yhdessä — tavoite 30 päivää kriittisissä

Tietoturvailmoitukset: katso `README.md` yhteystiedoista.

---

## Tunnetut rajoitukset ja kehityskohteet

| Kohde | Nykytila | Suositus |
|-------|----------|----------|
| HTTP-turvaotsikot | Ei asetettu sovelluksessa | Aseta nginx-proxyn kautta |
| Rate limiting | Muistissa oleva, yksittäinen instanssi | Redis tuotannossa |
| Webhook-URL-validointi | Ei whitelist-rajoitusta | Lisää URL-whitelist |
| Swagger UI | Aina käytössä | `AIR_DOCS_ENABLED=false` -tuki |
| CORS | Kovakoodatut kehitysoriginit | `AIR_CORS_ORIGINS`-tuki app.py:ssä |
| Tietokanta TLS | SQLite, ei verkkosalausväylää | OK — ei verkkoliikennettä |
| Webhook-salaisuudet | Selväkielisinä kantaan | Harkitse AES-salausta |
| Istunnon mitätöinti | JWT vanhenee automaattisesti | Mustaluettelo-tuki ennenaikaiseen mitätöintiin |

---

## Viitekehykset ja artiklaviitteet

- EU AI Act Art. 12 — Lokirekisterit
- EU AI Act Art. 17 — Laadunhallintajärjestelmä
- EU AI Act Art. 27 — FRIA (perusoikeuksien vaikutustenarviointi)
- EU AI Act Art. 49 — EU-tietokantaan rekisteröinti
- GDPR Art. 25 — Sisäänrakennettu tietosuoja
- GDPR Art. 32 — Käsittelyn turvallisuus
- GDPR Art. 33–34 — Tietoturvaloukkauksen ilmoittaminen
- Tietosuojalaki (1050/2018) — Kansallinen täydennys
- Laki digitaalisten palvelujen tarjoamisesta (306/2019) — § 23 tietoturva
