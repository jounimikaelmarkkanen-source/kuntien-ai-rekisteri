# Kuntien AI-rekisteri — Uhkamallinnus

Versio: 1.0.0 | Päivitetty: 2026-03-19

Tässä asiakirjassa analysoidaan Kuntien AI-rekisterin turvallisuusuhkat
STRIDE-menetelmällä. Uhkamalli on laadittu julkishallinnon AI-rekisterin
kontekstissa, ottaen huomioon kuntaympäristön erityispiirteet.

---

## Järjestelmän kuvaus

**Komponentit:**
- FastAPI-backend (Python 3.12+) — `backend/`
- React-frontend (TypeScript/Vite) — `frontend/`
- SQLite-tietokanta — `data/kuntien-ai-rekisteri.db`
- Tiedostojärjestelmä (liitteet, PDF:t) — `data/`
- Nginx reverse proxy (tuotannossa)
- Webhook-integraatiot (ulkoiset järjestelmät)

**Luottamusrajat:**
1. Julkinen internet → Nginx → FastAPI
2. FastAPI → SQLite (lokaali prosessi)
3. FastAPI → Tiedostojärjestelmä (lokaali)
4. FastAPI → Webhook-kohteet (ulkoiset)
5. Admin-käyttäjä vs. peruskäyttäjä vs. julkinen kansalainen

---

## STRIDE-analyysi

### S — Spoofing (Identiteetin väärentäminen)

#### Uhka S1: Kirjautumistietojen arvaaminen (Brute Force)

- **Kohdistuu:** `POST /api/auth/login`
- **Hyökkäystapa:** Automaattiset kirjautumisyritykset yleisillä salasanoilla
- **Vaikutus:** Luvaton pääsy organisaation AI-rekisteritietoihin
- **Todennäköisyys:** Kohtalainen — julkisesti saavutettava endpoint
- **Vakavuus:** Korkea

**Suojaukset:**
- Rate limiter: 5 yritystä / 5 minuuttia per IP (`auth_router.py` rivit 25–29)
- PBKDF2-SHA256 (260 000 iteraatiota) hidastaa offline-murtamista
- `secrets.compare_digest()` estää ajoitushyökkäykset

**Jäljellä olevat riskit:**
- Rate limiter muistissa — palvelimen uudelleenkäynnistys nollaa
- Ei IP-mustalistaa pitkäkestoisesta hyökkäyksestä

**Suositus:** Redis-pohjainen rate limiter + IP-musta lista automaatiolla

---

#### Uhka S2: JWT-tokenin väärentäminen

- **Kohdistuu:** Kaikki autentikoidut endpointit
- **Hyökkäystapa:** Heikolla salaisuudella allekirjoitetun tokenin murtaminen
  tai oletussalaisuuden (`change-me-in-production`) käyttö
- **Vaikutus:** Täysi pääsy sovellukseen halutuilla oikeuksilla
- **Todennäköisyys:** Matala (jos salaisuus asetettu oikein) / Kriittinen (jos oletus)
- **Vakavuus:** Kriittinen

**Suojaukset:**
- Käynnistyksen aikainen tarkistus: sovellus kieltäytyy käynnistymästä
  oletussalaisuudella tuotannossa (`app.py` rivi 61–68)
- HS256-algoritmi (HMAC-SHA256) — riittävä kun salaisuus on satunnainen
- 8 tunnin voimassaolo — rajoittaa varastetun tokenin elinkaaren

**Suositus:** Generoi salaisuus `openssl rand -hex 32`, harkitse RS256 (asymmetrinen)
isommassa käyttöönotossa

---

#### Uhka S3: API-avaimen väärentäminen tai kalastelu

- **Kohdistuu:** `X-API-Key` -header, kaikki API-endpointit
- **Hyökkäystapa:** API-avaimen kaappaaminen lokitiedostoista tai HTTPS-liikenteen
  sieppauksesta
- **Vaikutus:** Luvaton pääsy API-scopejen mukaisiin toimintoihin
- **Todennäköisyys:** Matala (HTTPS:n kanssa)
- **Vakavuus:** Kohtalainen — riippuu scopeista

**Suojaukset:**
- Avain näytetään vain luontihetkellä — kantaan tallennetaan vain SHA256-hash
- Scopepohjainen oikeuksien rajoitus
- Viimeinen käyttöaika kirjataan — epänormaali aktiviteetti havaittavissa

**Suositus:** API-avainten automaattinen vanhentuminen (esim. 1 vuosi)

---

### T — Tampering (Tietojen muokkaaminen)

#### Uhka T1: SQL-injektio

- **Kohdistuu:** Kaikki tietokantakyselyt
- **Hyökkäystapa:** Haitalliset merkkijonot tekstikentissä
- **Vaikutus:** Datan lukeminen, muokkaaminen tai poistaminen
- **Todennäköisyys:** Matala — kaikki kyselyt parametrisoituja
- **Vakavuus:** Kriittinen

**Suojaukset:**
- Kaikki kyselyt käyttävät `?`-paikkamerkkejä (aiosqlite)
- Pydantic-validointi ennen tietokantakirjoitusta

---

#### Uhka T2: Stored XSS (Tallennettu sivustojenvälinen komentosyöte)

- **Kohdistuu:** Vapaamuotoiset tekstikentät (`description`, `purpose`, jne.)
- **Hyökkäystapa:** HTML/JavaScript-koodin syöttäminen kenttiin, jotka renderöidään
  myöhemmin ilman karkaisua
- **Vaikutus:** Selainpohjainen komentosyöte muille käyttäjille
- **Todennäköisyys:** Kohtalainen — tekstikentät ovat laajoja
- **Vakavuus:** Kohtalainen

**Suojaukset:**
- `_strip_html()` regex-sanitointi kaikissa tekstikentissä (`models.py`)
- Frontend-renderöinti React:lla — JSX-muuttujat escapataan oletuksena

**Jäljellä olevat riskit:**
- Regex-pohjainen HTML-poisto ei täydellinen — suositellaan `bleach`-kirjastoa
- CSP-otsikko puuttuu sovellustasolta (asettava nginx:ssä)

---

#### Uhka T3: Path Traversal tiedostolatauksissa

- **Kohdistuu:** `POST /api/attachments`
- **Hyökkäystapa:** Tiedostonimi kuten `../../etc/passwd` tai `../config.py`
- **Vaikutus:** Palvelimen tiedostojen ylikirjoittaminen tai lukeminen
- **Todennäköisyys:** Matala — tiedostonimi korvataan
- **Vakavuus:** Korkea

**Suojaukset:**
- `_safe_filename()` korvaa alkuperäisen nimen UUID-pohjaisella nimellä
  — alkuperäistä nimeä ei koskaan käytetä tiedostopolkuna (`attachments_router.py` rivit 39–44)
- Organisaatiokohtainen hakemisto (`data/attachments/{org_id}/`)

---

#### Uhka T4: Tietokantatiedoston suora muokkaaminen

- **Kohdistuu:** `data/kuntien-ai-rekisteri.db`
- **Hyökkäystapa:** Suoran tiedostojärjestelmäpääsyn kautta tietokannan muokkaaminen
- **Vaikutus:** Datan korruptio tai luvaton muokkaus ilman audit-lokia
- **Todennäköisyys:** Matala tuotannossa (palvelinkäyttö rajoitettu)
- **Vakavuus:** Korkea

**Suojaukset:**
- Tiedostojärjestelmän käyttöoikeudet (`chmod 600`, omistaja palvelukäyttäjä)
- Systemd `ProtectSystem=strict` + `ReadWritePaths`

---

### R — Repudiation (Kiistäminen)

#### Uhka R1: Toimenpiteen kiistäminen

- **Kohdistuu:** Kaikki tietomuutostoimenpiteet
- **Hyökkäystapa:** Käyttäjä kiistää tehneensä muutoksia rekisteriin
- **Vaikutus:** Vastuullisuuden puuttuminen EU AI Act -vaatimusten noudattamisessa
- **Todennäköisyys:** Kohtalainen — kiistäminen helppo ilman lokeja
- **Vakavuus:** Kohtalainen (oikeudellinen riski)

**Suojaukset:**
- Kaikki luonti-, muokkaus- ja poistotoimenpiteet kirjataan `audit_log`-tauluun
- Kirjataan: `user_id`, `username`, `action`, `changes` (ennen/jälkeen JSON),
  `ip_address`, `timestamp`
- Audit-lokia ei voi muokata käyttöliittymästä (vain luku admin-näkymässä)
- Onnistuneet kirjautumiset kirjataan IP-osoitteineen

**Jäljellä olevat riskit:**
- Audit-lokin kirjaus voi epäonnistua ilman varsinaisen toimenpiteen epäonnistumista
  (logi-virheen käsittely `except Exception` — katso `audit.py` rivi 64)
- Ei kryptografista allekirjoitusta lokimerkinnöille

**Suositus:** Harkitse append-only-lokitiedostoa tietokannallisen audit-login lisäksi

---

### I — Information Disclosure (Tietovuoto)

#### Uhka I1: Pääsy toisen organisaation tietoihin

- **Kohdistuu:** Kaikki tietokantakyselyt
- **Hyökkäystapa:** Laillinen kirjautunut käyttäjä yrittää lukea toisen organisaation tietoja
  muuttamalla pyyntöparametrejä
- **Vaikutus:** Toisen kunnan AI-rekisteritietojen luvaton lukeminen
- **Todennäköisyys:** Matala — kaikki kyselyt suodattavat `org_id`:n mukaan
- **Vakavuus:** Korkea

**Suojaukset:**
- Jokainen tietokantakysely sisältää `WHERE org_id = ?` -ehdon
- JWT-tokenissa `org_id` — käyttäjä ei voi vaihtaa omaa `org_id`:tään
- Liitetiedostolataus tarkistaa `record["org_id"] != current_user["org_id"]`

---

#### Uhka I2: Sensitiivien tietojen vuoto virhevastauksissa

- **Kohdistuu:** Kaikki API-endpointit
- **Hyökkäystapa:** Provosoidut virhetilanteet paljastavat pinojäljen tai sisäiset polut
- **Vaikutus:** Hyökkääjä saa tietoa järjestelmän rakenteesta
- **Todennäköisyys:** Kohtalainen
- **Vakavuus:** Matala (tiedustelu-uhka)

**Suojaukset:**
- Globaali virhekäsittely (`app.py` rivit 184–191) palauttaa yleiset virhekoodit
- FastAPI:n oletusvirheviestit eivät paljasta pinojälkiä

**Jäljellä olevat riskit:**
- `/health`-endpoint paljastaa tietokantapolun — rajaa nginx:llä sisäverkkoon

---

#### Uhka I3: API-avaimen vuoto lokeissa

- **Kohdistuu:** Nginx-lokit, sovelluksen lokit
- **Hyökkäystapa:** API-avain lähetetään URL-parametrina (ei headerina)
- **Vaikutus:** API-avain tallentuu lokeissa selväkielisenä
- **Todennäköisyys:** Matala — toteutus käyttää headeria
- **Vakavuus:** Korkea

**Suojaukset:**
- API-avain luetaan `X-API-Key`-headerista (ei URL-parametrista)
- Header-arvoja ei kirjata nginx-lokeissa oletuksena

---

#### Uhka I4: Tietokantavarmuuskopion vuoto

- **Kohdistuu:** Varmuuskopiotiedostot
- **Hyökkäystapa:** Varmuuskopio päätyy vääriin käsiin
- **Vaikutus:** Kaikkien organisaation tietojen vuoto
- **Todennäköisyys:** Kohtalainen — jos varmuuskopiointiprosessia ei ole suojattu
- **Vakavuus:** Kriittinen

**Suojaukset:** (vaatii konfigurointia)
- Varmuuskopioiden salaus GPG:llä ennen siirtoa (ks. `DEPLOYMENT-SECURITY.md`)
- Pääsynhallinta varmuuskopiohakemistoon

---

### D — Denial of Service (Palvelunestohyökkäys)

#### Uhka D1: Tiedostolatauksilla resurssien kuluttaminen

- **Kohdistuu:** `POST /api/attachments`
- **Hyökkäystapa:** Suuri määrä tiedostoja tai erittäin suuri yksittäinen lataus
- **Vaikutus:** Levytilan täyttyminen, sovelluksen hidastuminen
- **Todennäköisyys:** Kohtalainen
- **Vakavuus:** Kohtalainen

**Suojaukset:**
- Tiedostokoon raja: 10 Mt (`MAX_SIZE = 10 * 1024 * 1024`)
- Nginx-tason raja: `client_max_body_size 11M`
- Tyhjien tiedostojen esto

**Suositus:** Lisää kokonaiskvootit per organisaatio

---

#### Uhka D2: Kirjautumispäätteen ylikuormitus

- **Kohdistuu:** `POST /api/auth/login`
- **Hyökkäystapa:** Massiivinen määrä kirjautumispyyntöjä
- **Vaikutus:** Palvelimen resurssien loppuminen, lailliset käyttäjät eivät pääse sisään
- **Todennäköisyys:** Kohtalainen
- **Vakavuus:** Kohtalainen

**Suojaukset:**
- Rate limiter per IP (5/5 min)
- Nginx voi rajoittaa lisää: `limit_req_zone` + `limit_req`

```nginx
# Nginx rate limiting kirjautumiselle
limit_req_zone $binary_remote_addr zone=login:10m rate=10r/m;
location /api/auth/login {
    limit_req zone=login burst=5 nodelay;
    proxy_pass http://127.0.0.1:8000;
}
```

---

#### Uhka D3: Tietokantakoon kasvu audit-logista

- **Kohdistuu:** `audit_log`-taulu
- **Hyökkäystapa:** Massiivinen määrä toimenpiteitä kasvattaa tietokannan
- **Vaikutus:** Levytila loppuu, sovellus hidastuu
- **Todennäköisyys:** Matala normaaleissa käyttötapauksissa
- **Vakavuus:** Matala

**Suositus:** Automaattinen vanhojen audit-merkintöjen poisto (>365 päivää)

---

### E — Elevation of Privilege (Oikeuksien laajentaminen)

#### Uhka E1: Roolin väärentäminen JWT-tokenissa

- **Kohdistuu:** Admin-endpointit
- **Hyökkäystapa:** JWT-tokenin muokkaaminen `"role": "admin"` -arvoon
- **Vaikutus:** Täydet admin-oikeudet ilman valtuutusta
- **Todennäköisyys:** Ei mahdollinen (JWT allekirjoitettu)
- **Vakavuus:** Kriittinen

**Suojaukset:**
- JWT:n allekirjoitus HS256:lla — muokattu token ei läpäise tarkistusta
- `require_admin` dependency tarkistaa `role`-kentän validoidusta tokenista

---

#### Uhka E2: Tavallinen käyttäjä tekee admin-toimenpiteitä

- **Kohdistuu:** Admin-endpointit (`/api/auth/users`, `/api/audit`, jne.)
- **Hyökkäystapa:** Kirjautunut `user`-roolin käyttäjä kutsuu admin-endpointtia
- **Vaikutus:** Luvaton pääsy hallintotoimintoihin
- **Todennäköisyys:** Matala — endpointit suojattu
- **Vakavuus:** Korkea

**Suojaukset:**
- `require_admin` dependency palauttaa HTTP 403 `user`-roolille
- Roolit tallennettu JWT-tokeniin — ei muokattavissa ilman uutta kirjautumista

---

#### Uhka E3: API-avaimen scope-laajentaminen

- **Kohdistuu:** API-endpointit
- **Hyökkäystapa:** `read`-scopella varustettu avain yrittää kirjoitustoimenpiteitä
- **Vaikutus:** Luvaton tietojen muokkaus
- **Todennäköisyys:** Matala — scope tarkistetaan
- **Vakavuus:** Kohtalainen

**Suojaukset:**
- `require_scope(scope)` dependency tarkistaa API-avaimen scopet (`auth.py` rivi 133)
- JWT-käyttäjillä (admin/user) kaikki scopet — API-avainten scopet rajoitettuja

---

## Riskimatriisi

| Uhka | Todennäköisyys | Vaikutus | Riskitaso | Mitigaatiotila |
|------|----------------|----------|-----------|----------------|
| S1: Brute Force | Kohtalainen | Korkea | Korkea | Osittain mitigoitu |
| S2: JWT-väärentäminen | Matala* | Kriittinen | Korkea | Mitigoitu |
| S3: API-avaimen kaappaus | Matala | Kohtalainen | Kohtalainen | Mitigoitu |
| T1: SQL-injektio | Matala | Kriittinen | Kohtalainen | Mitigoitu |
| T2: Stored XSS | Kohtalainen | Kohtalainen | Kohtalainen | Osittain mitigoitu |
| T3: Path Traversal | Matala | Korkea | Kohtalainen | Mitigoitu |
| T4: DB-tiedoston muokkaus | Matala | Korkea | Kohtalainen | Konfiguroitava |
| R1: Toimenpiteen kiistäminen | Kohtalainen | Kohtalainen | Kohtalainen | Mitigoitu |
| I1: Org-rajat ylitys | Matala | Korkea | Kohtalainen | Mitigoitu |
| I2: Virheviestit | Kohtalainen | Matala | Matala | Mitigoitu |
| I3: API-avain lokeissa | Matala | Korkea | Matala | Mitigoitu |
| I4: Varmuuskopio vuoto | Kohtalainen | Kriittinen | Korkea | Konfiguroitava |
| D1: Tiedostoylikuormitus | Kohtalainen | Kohtalainen | Kohtalainen | Mitigoitu |
| D2: Login DoS | Kohtalainen | Kohtalainen | Kohtalainen | Osittain mitigoitu |
| E1: JWT rooli-väärentäminen | Ei mahdollinen | Kriittinen | Matala | Mitigoitu |
| E2: Role escalation | Matala | Korkea | Kohtalainen | Mitigoitu |

*Matala **jos** JWT-salaisuus asetettu oikein — kriittinen oletussalaisuudella

---

## Kuntaympäristön erityisuhkat

### Sisäpiirihyökkäykset

Kuntaympäristössä suurin todellinen uhka on sisäinen — viranomaisasemassa
oleva henkilö voi yrittää muokata rekisteritietoja luvattomasti.

**Mitigaatio:**
- Kaikki muutokset kirjautuvat audit-lokiin käyttäjätunnuksella
- Admin-toimenpiteet eroteltuja (erilliset tunnukset)
- Säännölliset audit-loki-tarkistukset

### Tietopyynnöt ulkopuolelta (julkisuuslaki)

Julkisuuslain (621/1999) nojalla tehtävät tietopyynnöt voivat kohdistua
rekisterin sisältöön. Julkinen rekisteri (`/api/public/register`) on
tarkoituksella julkinen — sen tietosisältöä ei pidetä salaisena.

**Mitigaatio:**
- Julkinen ja sisäinen näkymä eroteltu (`PublicSystemOut` vs. `SystemOut`)
- FRIA-arvioinnit ovat sisäisiä — ei julkisessa rekisterissä

### Sosiaaliset hyökkäykset (Phishing)

IT-henkilökunta voidaan huijata luovuttamaan kirjautumistietoja.

**Mitigaatio:**
- Tietoisuuskoulutus
- MFA (monivaiheinen tunnistautuminen) — **ei vielä toteutettu, suositellaan**

---

## Kehityssuositukset prioriteettijärjestyksessä

| Prioriteetti | Toimenpide | Vaikutus |
|--------------|------------|----------|
| P1 | Redis-pohjainen rate limiter | Kestävä DoS/brute-force -suojaus |
| P1 | MFA (TOTP) admin-käyttäjille | Sisäpiiriuhkien vähentäminen |
| P2 | CSP-otsikko sovellustasolla | XSS-suojauksen vahvistaminen |
| P2 | Varmuuskopioiden salaus | Tietovuotoriskin vähentäminen |
| P2 | API-avainten automaattinen vanhentuminen | Kompromisoidun avaimen elinkaaren rajoitus |
| P3 | `bleach`-kirjasto HTML-sanitointiin | Robustimpi XSS-suojaus |
| P3 | Append-only audit-lokitiedosto | Kiistämättömyys |
| P3 | Organisaatiokohtaiset tiedostokiintiöt | DoS-suojaus |
