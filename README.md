# Kuntien AI-rekisteri

EU AI Act -vaatimustenmukaisuustyökalu Suomen kunnille. Auttaa kuntia täyttämään tekoälysäädöksen (EU) 2024/1689 velvoitteet erityisesti Art. 27 (FRIA), Art. 49 (rekisteröinti) ja Art. 9 (riskienhallinta) osalta.

## Ominaisuudet

- **PreScreen** — Esitarkistus: onko järjestelmä tekoäly, mikä riskitaso, tarvitaanko FRIA (Art. 3, Art. 6)
- **FRIA-velho** — Vaiheistettu perusoikeuksien vaikutustenarviointi (Art. 27) kahdeksassa kategoriassa
- **Algoritmirekisteri** — Julkinen rekisteri käytössä olevista tekoälyjärjestelmistä (Art. 49)
- **Riskiluokittelu (AIRA)** — Pikaarviointi EU AI Act -riskitasoille (prohibited / high / limited / minimal)
- **Vaatimustenmukaisuuskalenteri** — EU AI Act -deadlinet ja organisaation muistutukset
- **PDF-vienti** — FRIA-raporttien PDF-vienti arkistointia varten
- **EU-rekisterivienti** — JSON-vienti Art. 49 -rekisteröintiä varten
- **Käyttäjähallinta** — Roolipohjainen pääsynhallinta (admin / käyttäjä)

## Pikaohje

### Käynnistys kehitysympäristössä

```bash
# Kloonaa ja siirry hakemistoon
git clone <repo-url>
cd kuntien-ai-rekisteri

# Backend
python -m venv .venv
source .venv/bin/activate
pip install -e .
python -m uvicorn backend.app:app --reload

# Frontend (toisessa terminaalissa)
cd frontend
npm install
npm run dev
```

Sovellus aukeaa osoitteessa `http://localhost:5173` (frontend) ja `http://localhost:8000` (API).

Oletustunnukset: `admin` / `admin123`

### Käynnistys start.sh-skriptillä

```bash
chmod +x start.sh
./start.sh
```

### Docker-käynnistys

```bash
# Kopioi ympäristömuuttujat
cp .env.example .env

# Rakenna ja käynnistä
docker compose up -d

# Seuraa lokeja
docker compose logs -f
```

Sovellus aukeaa osoitteessa `http://localhost:8000`.

## Kuvakaappaukset

_Kuvakaappaukset tulossa_

- Kojelauta (riskijakauma, FRIA-tilanne, tulevat deadlinet)
- FRIA-velho (8-vaiheinen arviointi)
- Julkinen algoritmirekisteri
- Riskiluokittelu (AIRA-pikaarviointi)
- Vaatimustenmukaisuuskalenteri

## API-dokumentaatio

Swagger UI: `http://localhost:8000/docs`

ReDoc: `http://localhost:8000/redoc`

Keskeisiä päätepisteitä:

| Metodi | Polku | Kuvaus |
|--------|-------|--------|
| POST | `/api/auth/login` | Kirjautuminen, palauttaa JWT-tokenin |
| GET | `/api/dashboard` | Kojelautan tilastot |
| GET | `/api/systems` | AI-järjestelmien lista |
| POST | `/api/systems` | Uuden järjestelmän rekisteröinti |
| GET | `/api/fria` | FRIA-arviointien lista |
| POST | `/api/fria` | Uusi FRIA-arviointi |
| POST | `/api/risk/classify` | Riskiluokittelu (AIRA) |
| POST | `/api/risk/prescreen` | Esitarkistus |
| GET | `/api/settings` | Organisaatioasetukset |
| GET | `/api/public/register` | Julkinen rekisteri (ei vaadi kirjautumista) |
| GET | `/api/export/eu-registration` | EU Art. 49 -vienti |

## Ympäristömuuttujat

```env
# Pakollinen — vaihda tuotannossa
JWT_SECRET=vaihda-tuotannossa-vahva-salaisuus

# Valinnainen
DB_PATH=data/kuntien-ai-rekisteri.db
HOST=0.0.0.0
PORT=8000
RELOAD=false
```

## Tekniset tiedot

| Komponentti | Teknologia |
|-------------|-----------|
| Backend | Python 3.12+, FastAPI, aiosqlite |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| Tietokanta | SQLite (WAL-moodi) |
| Autentikointi | JWT (python-jose) |
| PDF-vienti | PyMuPDF |
| Konttiajoympäristö | Docker, docker compose |

## Kehittäminen

### Riippuvuuksien asennus

```bash
# Backend
pip install -e .

# Frontend
cd frontend && npm install
```

### Testaus

```bash
# Ruff-tarkistus
pip install ruff
ruff check backend/

# TypeScript-tarkistus
cd frontend && npx tsc --noEmit

# Frontendin rakennus
cd frontend && npm run build
```

### Tietokannan alustus

Tietokanta alustetaan automaattisesti sovelluksen käynnistyessä. Kehitysdatan syöttö:

```bash
python -m backend.seed
```

## EU AI Act -viitekehys

Sovellus tukee seuraavia EU AI Actin artikloja:

| Artikla | Velvoite | Tuki |
|---------|----------|------|
| Art. 3(1) | Tekoälyjärjestelmän määritelmä | PreScreen |
| Art. 5 | Kielletyt käytännöt | Riskiluokittelu |
| Art. 6 | Korkean riskin luokittelu | AIRA |
| Art. 9 | Riskienhallintajärjestelmä | Rekisteri |
| Art. 11 | Tekninen dokumentaatio | Rekisteri |
| Art. 27 | FRIA — perusoikeuksien arviointi | FRIA-velho |
| Art. 43 | Vaatimustenmukaisuusarviointi | Kalenteri |
| Art. 49 | EU-rekisteröinti | Vienti |
| Art. 50 | Läpinäkyvyysvelvoitteet | Rekisteri |

Velvoitteiden voimaantulo: **2.8.2026**. Kansallinen markkinavalvontaviranomainen: **Traficom**.

## Osallistuminen

Kehitysideat ja virheraportoinnit GitHubin Issues-toiminnon kautta. Pull requestit tervetulleita.

1. Forkkaa repositorio
2. Luo ominaisuushaara (`git checkout -b feature/ominaisuus`)
3. Commitoi muutokset (`git commit -m "Add ominaisuus"`)
4. Pushaa haara (`git push origin feature/ominaisuus`)
5. Avaa Pull Request

## Lisenssi

[EUPL-1.2](https://joinup.ec.europa.eu/collection/eupl/eupl-text-eupl-12) — Euroopan unionin julkinen lisenssi 1.2

Valittu lisenssi siksi, että EUPL on yhteensopiva AGPL:n, GPL:n ja MPL:n kanssa ja se on hyväksytty EU:n avoimen lähdekoodin strategiassa.

## Yhteystiedot ja credits

Kehitetty Tampereen kaupungin AI-ohjelman tarpeisiin.

- Tampereen kaupunki — AI-ohjelma
- EU AI Act -viitekehys: [EUR-Lex 2024/1689](https://eur-lex.europa.eu/legal-content/FI/TXT/?uri=CELEX%3A32024R1689)
- FRIA-malli: Amsterdam / Helsinki -algoritmirekisteri

---

_Kuntien AI-rekisteri — avointa lähdekoodia Suomen kunnille_
