# Kuntien AI-rekisteri — Kehityssuunnitelma v2.1

*Päivitetty: 2026-03-19*
*Pohjautuu: FRIA-luokitteluohje ja jatkokehityssuunnitelma v1.0 (maaliskuu 2026)*

## Tilannekatsaus

### Nykyinen koodipohja (v2.0 — päivitetty 2026-03-19)
- **Backend**: ~25 Python-tiedostoa, ~3 500 riviä, FastAPI + SQLite
- **Frontend**: 14 React-sivua + 12 komponenttia, ~3 500 riviä
- **Tietokanta**: SQLite (aiosqlite), WAL-tila, 5 taulua + migraatiojärjestelmä
- **API**: 9 routeria, ~30 endpointtia, JWT-autentikointi (PBKDF2-SHA256)

### Toteutetut v2-ominaisuudet (FRIA-ohjeen pohjalta)
- **7 EU Charter -klusteria** (korvaa vanhat 8 kategoriaa): ihmisarvo, yhdenvertaisuus, yksityisyys+tietosuoja, vapausoikeudet, oikeusturva, solidaarisuus, demokratia
- **Todennäköisyys × vakavuus** -matriisi (1-9 asteikko, 4 riskitasoa)
- **DPIA-integraatio** (Art. 27(4)): viite, kattavuusmerkintä, 30-40% ajansäästö
- **Lieventämistoimenpiteet** (Moduuli D): tekniset, organisatoriset, menettelylliset, seuranta
- **Esitarkistus (PreScreen)**: 4-vaiheinen päätöspuu — tarvitaanko FRIA, raportointi
- **Art. 27 -tarkistuslista** PDF-raportissa
- **Migraatiojärjestelmä**: automaattiset skeemamigraatiot
- **Digital Omnibus -huomio**: deadlinen epävarmuus dokumentoitu

### Jäljellä olevat tunnetut ongelmat
1. Single-tenant (yksi organisaatio per instanssi)
2. Ei audit trail / muutoshistoriaa
3. Ei automatisoituja testejä
4. Ei Docker-konttia
5. `/api/settings` endpoint puuttuu backendista
6. Versionhallinta (Art. 27(2) vaatii arvioinnin päivityshistoriaa) — kenttä olemassa, ei UI:ta

---

## Vaihe 1: Julkaisuvalmistelu (viikot 1-2, ~21h)

### 1.1 Kriittiset bugikorjaukset
- [ ] Luo `backend/routers/settings_router.py` (GET/PUT `/api/settings`)
- [ ] Korjaa `RiskClassifier.tsx` kenttänimet (`reasoning`, `matched_keywords`)
- [ ] FRIA-arvioinnin versionhallinta-UI (Art. 27(2) päivitysvelvoite)
- [ ] WCAG 2.1 AA -tarkistus (digipalvelulain vaatimus julkiselle sektorille)

### 1.2 Docker-kontainerisointi
- [ ] `Dockerfile` (monivaiheinen: frontend build + backend)
- [ ] `docker-compose.yml`
- [ ] `.dockerignore`

### 1.3 GitHub-repositorio ja CI/CD
- [ ] `.github/workflows/ci.yml` (ruff, tsc, build)
- [ ] `README.md` (suomeksi, kuvakaappaukset)
- [ ] `LICENSE` (EUPL-1.2)
- [ ] `CONTRIBUTING.md`

### 1.4 Landing page ja demo
- [ ] `frontend/src/pages/Landing.tsx` (EU AI Act -laskuri, tuote-esittely)
- [ ] Demoinstanssi Fly.io/Railway:lle

### Mittarit
- GitHub-repositorio julkinen ja tähditetävissä
- Docker-kuva buildautuu CI:ssä
- Demo-URL toimii

---

## Vaihe 2: Ensimmäiset asiakkaat (viikot 3-4, ~32h)

### 2.1 LLM-avusteinen FRIA-arviointi
- [ ] `backend/services/llm_fria.py` — kaksikerroksinen LLM (lokaali + premium)
- [ ] `POST /api/fria/llm-assess` endpoint
- [ ] FriaWizard: "AI-avusteinen arviointi" -nappi
- [ ] Data-luokittelu: sensitive → lokaali malli, internal → cloud OK
- [ ] Konfigurointi: `AIR_LLM_PROVIDER=ollama|gemini|none`

### 2.2 Audit trail / muutoshistoria
- [ ] Tietokanta: `audit_log` -taulu
- [ ] `backend/services/audit.py`
- [ ] `GET /api/audit` endpoint
- [ ] Frontend: `AuditLog.tsx` tai tab SystemDetail:iin

### 2.3 Sähköpostimuistutukset
- [ ] `backend/services/email_service.py` (SMTP)
- [ ] Templates: deadline lähestyy (30pv, 7pv, 1pv)
- [ ] `backend/services/scheduler.py` (taustatarkistus)
- [ ] Settings-sivulle sähköpostiasetukset

### 2.4 Dokumenttien liittäminen
- [ ] Tietokanta: `attachments` -taulu
- [ ] `backend/routers/attachments_router.py`
- [ ] Drag & drop UI SystemDetail ja FriaReport -sivuille
- [ ] Max 10 MB, PDF/DOCX/XLSX/PNG/JPG

### 2.5 Tietokantamigraatiot
- [ ] `backend/migrations.py` (versioitu, automaattinen)

### Liiketoimintatoimet
- [ ] Kontaktointi: Kuntaliitto-verkosto, TOP 10 kuntaa
- [ ] Demo-webinar: "EU AI Act ja kunnat — FRIA-velvoite 4 kuukaudessa"
- [ ] LinkedIn: 2 artikkelia/viikko
- [ ] tietopolitiikka.fi: artikkeli ja linkki demoon

### Mittarit
- Vähintään 5 kuntaa kokeilee demoa
- Vähintään 2 Letter of Intent
- LLM-FRIA >80% tarkkuus verrattuna manuaaliseen

---

## Vaihe 3: Product-market fit (kuukaudet 2-3, ~50h)

### 3.1 i18n-tuki (fi/sv/en)
- [ ] `react-i18next` frontend
- [ ] `backend/locales/` käännöstiedostot
- [ ] FRIA-kysymykset 3 kielellä
- [ ] PDF-raportti valitulla kielellä
- [ ] Kielenvalitsin Sidebar-komponenttiin

### 3.2 Raportointi ja analytiikka
- [ ] `frontend/src/pages/Reports.tsx`
- [ ] `GET /api/reports/compliance-summary`
- [ ] `GET /api/reports/fria-trends`
- [ ] `GET /api/reports/risk-heatmap`

### 3.3 API-avaimet ja integratiokontrolli
- [ ] Tietokanta: `api_keys` -taulu
- [ ] API-avain vaihtoehto JWT:lle
- [ ] Scopes: `read:systems`, `write:systems`, `read:fria`, `write:fria`

### 3.4 Webhook-tuki
- [ ] Tietokanta: `webhooks` -taulu
- [ ] `backend/services/webhook_service.py`
- [ ] Tapahtumat: system.created, fria.completed, deadline.approaching
- [ ] HMAC-SHA256 allekirjoitus

### 3.5 Mobiiliresponsiivisuus
- [ ] Layout: hamburger-valikko mobiilille
- [ ] Sidebar: sheet/drawer mobiililla

### Liiketoimintatoimet
- [ ] 3-5 pilottikuntaa (3kk ilmainen, strukturoitu palaute)
- [ ] Kuntaliitto-kumppanuus (virallinen suositus)
- [ ] Hinnoittelu: Starter (ilmainen, 3 järjestelmää), Pro (299 €/kk), Enterprise (899 €/kk)

---

## Vaihe 4: Skaalaus (kuukaudet 4-6, ~76h)

### 4.1 Multi-tenant-arkkitehtuuri
- [ ] Rivipohjainen eristys (org_id kaikissa kyselyissä)
- [ ] Organisaation luonti rekisteröitymisessä
- [ ] Julkinen rekisteri: `/register/{org_slug}`

### 4.2 SQLite → PostgreSQL
- [ ] `asyncpg` riippuvuus
- [ ] `backend/db_postgres.py` abstraktio
- [ ] Docker Compose: PostgreSQL-palvelu
- [ ] Migraatioskripti SQLite → PostgreSQL

### 4.3 SSO / SAML / OIDC
- [ ] `backend/routers/sso_router.py`
- [ ] Azure AD -integraatio (kuntien yleisin)
- [ ] "Kirjaudu organisaatiolla" -nappi

### 4.4 Tietoturvakovetus
- [ ] Rate limiting (slowapi)
- [ ] CSP-headerit
- [ ] HTTPS-pakotus
- [ ] 2FA-tuki (TOTP)
- [ ] Pentest ennen enterprise-myyntiä

### 4.5 Stripe-maksuintegraatio
- [ ] `backend/services/billing.py`
- [ ] Checkout Sessions (SaaS-tilaukset)
- [ ] Feature-gating middleware
- [ ] Free / Pro / Enterprise -planit

### Liiketoimintatoimet
- [ ] Enterprise-myynti TOP 20 kuntaan
- [ ] Kuntaliitto: keskitetty lisenssisopimus
- [ ] EUROCITIES: pohjoismainen laajennus
- [ ] **ARR-tavoite**: 10 kuntaa × 299-899 €/kk = 36k-108k €

---

## Vaihe 5: Alusta (kuukaudet 7-12, ~96h)

### 5.1 FRIA-mallikirjasto
- [ ] Valmiit FRIA-pohjat: chatbot, rekrytointi, sosiaalipalvelut, infrastruktuuri
- [ ] "Käytä pohjaa" -nappi wizardiin

### 5.2 Kansainvälinen laajennus
- [ ] Käännökset: da, nb, de, nl
- [ ] Paikalliset säädösviittaukset per maa
- [ ] Pohjoismainen pilotti: Helsinki, Tukholma, Kööpenhamina

### 5.3 GraphRAG-integraatio (OpenClaw)
- [ ] Neo4j: EU AI Act artiklojen suhdepuu FRIA-kontekstiin
- [ ] Signal pipeline: AI Act -päivitykset automaattisesti kalenteriin
- [ ] CRAG + HyDE: älykäs FRIA-vastausten generointi

### 5.4 Compliance-as-a-Service API
- [ ] `POST /api/v1/assess` — riskiluokittelu
- [ ] `POST /api/v1/fria` — FRIA-arviointi
- [ ] Rate limiting, API-avaimet, käyttömaksut

### 5.5 Marketplace
- [ ] Kuntien FRIA-arvioinnit jaettavissa (anonymisoituna)
- [ ] Konsulttifirmojen FRIA-palvelut
- [ ] Toimittajien pre-assessed AI-järjestelmät

---

## Tietoturva ja compliance

### Välittömät korjaukset
1. SQL-kenttänimien whitelist `database.py` UPDATE-lauseissa
2. JWT-salaisuuden pakotus tuotannossa (ei oletusarvoa)
3. Admin-salasanan pakollinen vaihto ensimmäisellä kirjautumisella
4. CORS-originit ympäristömuuttujista

### Compliance (työkalun oma)
- GDPR Art. 28: tietojenkäsittelysopimus SaaS-asiakkaille
- DPIA koska käsitellään julkishallinnon AI-tietoja
- Tietojen sijainti: EU-alue (Fly.io/Railway EU-regionit)
- Ei tarvitse FRIA-arviointia (ei tee päätöksiä)

---

## Kilpailullinen vallihauta

### Tekninen
- Suomenkielinen FRIA (27 kysymystä, kansallinen lainsäädäntö) — ainut laatuaan
- Art. 49 EU-tietokannan vientimuoto valmiina
- Avoin lähdekoodi (EUPL) — luottamus julkishallinnossa

### Verkosto
- Kuntaliitto-kumppanuus
- First mover: 4,5 kk deadlineen
- Tampereen referenssikunta (Jounin asema)
- Data network effect: enemmän kuntia → paremmat FRIA-pohjat

### Regulaatio
- Traficom-yhteistyö (sandbox-pilotointi)
- EU:n virallisen tietokannan integraatio ensimmäisenä

---

## Yhteenveto

| Vaihe | Aikataulu | Työmäärä | Keskeinen tuotos |
|-------|-----------|----------|-----------------|
| 1. Julkaisuvalmistelu | Viikot 1-2 | ~21h | GitHub, Docker, demo, CI/CD |
| 2. Ensimmäiset asiakkaat | Viikot 3-4 | ~32h | LLM-FRIA, audit trail, sähköposti |
| 3. Product-market fit | Kk 2-3 | ~50h | i18n, raportointi, API, mobiili |
| 4. Skaalaus | Kk 4-6 | ~76h | Multi-tenant, PostgreSQL, SSO, Stripe |
| 5. Alusta | Kk 7-12 | ~96h | Marketplace, kansainvälinen, CaaS |
| **Yhteensä** | **12 kuukautta** | **~275h** | **ARR 120k-420k €** |

### Välittömästi aloitettavat (tänään)
1. GitHub-repo (yksityinen alkuun)
2. Korjaa Settings-endpoint
3. Korjaa RiskClassifier.tsx kenttänimet
4. Dockerfile + docker-compose.yml
5. README.md
