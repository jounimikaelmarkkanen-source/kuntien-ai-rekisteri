# Kuntien AI-rekisteri — UX-testiraportti

*Testattu: 2026-03-19 | 4 agenttia, 4 eri näkökulmaa, oikea API-data*

## Testaajat

| Rooli | Löydökset |
|-------|-----------|
| **Marja** — Kunnan IT-päällikkö (Jyväskylä) | Koko käyttäjäpolku, onboarding, riskiluokittelu |
| **Timo** — Tietosuojavastaava (Tampere) | Art. 27 compliance, DPIA, LLM-arviointi, auditointi |
| **Anna + toimittaja + kehittäjä** | Julkinen rekisteri, läpinäkyvyys, API-laatu |
| **QA-insinööri** | Tietoturva, edge caset, validointi, data-integriteetti |

---

## KRIITTISET LÖYDÖKSET (P0)

### 1. JWT-salaisuus oletusarvo (QA)
`config.py:19`: `jwt_secret = "change-me-in-production"` — kuka tahansa voi luoda admin-tokenin.
**Korjaus**: Kieltäydy käynnistymästä oletusarvolla tuotannossa.

### 2. Ei rate limitingiä loginissa (QA)
20 epäonnistunutta kirjautumista 0.4 sekunnissa. Brute force triviaali.
**Korjaus**: slowapi tai eksponentiaalinen viive.

### 3. API-avainten scopet eivät vaikuta (Timo)
Avain scopella `read:systems` voi silti luoda FRIA:ja, muokata asetuksia, hyväksyä arviointeja.
**Korjaus**: Tarkista scopet jokaisessa endpointissa.

---

## KORKEAT LÖYDÖKSET (P1)

### 4. Salasanapolitiikka puuttuu
Tyhjä salasana ("") hyväksytään. `UserCreate`-mallissa ei validointia.

### 5. XSS-injektio tallennetaan
`<script>alert(1)</script>` tallentuu suoraan kaikkiin tekstikenttiin (nimi, kuvaus).
React escapee JSX:ssä, mutta PDF-generointi voi olla haavoittuva.

### 6. SSRF webhook-URL:ien kautta
Webhook hyväksyy minkä tahansa URL:n, ml. `http://169.254.169.254/` (AWS metadata).

### 7. Sekamuotoinen FRIA-vastaus aiheuttaa HTTP 500
`{"hd_1": 2, "hd_2": {"likelihood": 1, "severity": 1}}` — kaataa palvelimen.

### 8. SystemUpdate puuttuvat validaattorit
`risk_level: "EXTREME"` tuottaa 500 (SQLite CHECK constraint), ei 422.

### 9. `fria_pending_approval` laskee väärin (IT-päällikkö)
Laskee `draft`-statusta, ei `completed`-statusta. Väärä johdon raportti.

---

## COMPLIANCE-AUKOT (Timo/DPO)

### 10. Art. 27(1)(b) puuttuu
Ei kenttiä käyttötiheys, -ajanjakso tai -volyymi (päätökset/viikko).

### 11. Art. 27(1)(c) puuttuu
Ei kenttiä kohdehenkilöryhmille tai maantieteelliselle laajuudelle.

### 12. Art. 27(3) puuttuu
Ei mekanismia FRIA-tulosten lähettämiseen Traficomille.

### 13. Art. 27(2) versionhallinta puutteellinen
`version`-kenttä olemassa mutta ei UI:ta eikä historiahakua.

### 14. FRIA ilman system_id ei laske compliance-pisteisiin (IT-päällikkö)
`system_id` on vapaaehtoinen — unohtaminen hävittää arvioinnin näkyvistä.

---

## KÄYTTÄJÄKOKEMUS-ONGELMAT

### 15. Ei onboarding-opastusta (IT-päällikkö)
Dashboard näyttää tyhjät tilastot ilman ohjausta. "Mitä teen ensin?"

### 16. Riskiluokittelija osaa vain suomea (IT-päällikkö)
"AI CV screening for recruitment" → minimal risk (pitäisi olla high).

### 17. Riskitasojen selitys puuttuu julkisesta rekisteristä (Anna)
"high" näkyy, mutta mitä se tarkoittaa kuntalaiselle?

### 18. Yhteystiedot puuttuvat (Anna)
Vastuuhenkilö nimetty tehtävänimikkeellä, ei sähköpostia/puhelinta.

### 19. `data_sources` puuttuu julkisesta API:sta (Anna — BUGI)
`PublicSystemOut`-mallista puuttuu kenttä, frontend yrittää näyttää sitä.

### 20. transparency_score ylittää/alittaa 100 (IT-päällikkö)
`human_oversight` lasketaan kahdesti, maksimipistemäärä on 77 eikä 100.

### 21. Ei paginointia/hakua (kaikki)
Kaikki listat palautetaan kerralla. 50+ järjestelmän kunnassa ongelmallista.

### 22. Ei palautekanavaa kuntalaisille (Anna)
Yksisuuntainen tiedonjako, ei dialogia.

---

## DPO:N KOKONAISARVIO: 62/100

Hyvä perusta, mutta kriittisiä aukkoja ennen 2.8.2026 deadlinea:
- FRIA kattaa Art. 27(1)(a) ja (d) hyvin (7 klusteria, likelihood×severity)
- Puuttuu: (b) käyttötiedot, (c) kohderyhmät, (3) viranomaisilmoitus
- LLM-arviointi hyvä esiseulontaan, mutta antaa klusteritason pisteet (ei kysymystasoa)
- Audit log olemassa mutta puuttuu integriteettivarmistus

---

## PRIORISOITU KORJAUSLISTA

| # | Prioriteetti | Korjaus | Vaativuus |
|---|-------------|---------|-----------|
| 1 | P0 | JWT-salaisuuden pakotus tuotannossa | Triviaali |
| 2 | P0 | Rate limiting loginiin | Pieni |
| 3 | P0 | API-avainten scope enforcement | Keskisuuri |
| 4 | P1 | Salasanapolitiikka (min 8 merkkiä) | Triviaali |
| 5 | P1 | SystemUpdate validaattorit | Triviaali |
| 6 | P1 | Mixed FRIA format crash fix | Pieni |
| 7 | P1 | `fria_pending_approval` bugi | Triviaali |
| 8 | P1 | `data_sources` julkiseen API:in | Triviaali |
| 9 | P1 | Webhook SSRF-suojaus | Pieni |
| 10 | P2 | Riskiluokittelija: englanninkieliset avainsanat | Pieni |
| 11 | P2 | Onboarding-tarkistuslista dashboardiin | Pieni |
| 12 | P2 | Riskitasojen selitys julkiseen rekisteriin | Pieni |
| 13 | P2 | Tyhjien kenttien validointi | Pieni |
| 14 | P2 | Paginointi ja haku | Keskisuuri |
| 15 | P2 | Art. 27(1)(b-c) kentät | Keskisuuri |
| 16 | P2 | FRIA-versiohistorian haku | Pieni |
| 17 | P2 | transparency_score laskentavirhe | Pieni |
| 18 | P3 | Kansankielinen tiivistelmä järjestelmille | Pieni |
| 19 | P3 | Yhteystiedot julkiseen rekisteriin | Pieni |
| 20 | P3 | Palautekanava kuntalaisille | Keskisuuri |
