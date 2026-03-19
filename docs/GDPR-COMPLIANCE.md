# Kuntien AI-rekisteri — GDPR-vaatimustenmukaisuus

Versio: 1.0.0 | Päivitetty: 2026-03-19

Tämä asiakirja kuvaa Kuntien AI-rekisterin henkilötietojen käsittelyn
GDPR (2016/679) -asetuksen mukaisesti. Asiakirja on tarkoitettu
kunnille rekisterinpitäjän velvoitteiden täyttämiseksi.

---

## 1. Käsiteltävät henkilötiedot

### 1.1 Käyttäjätilit

| Kenttä | Kuvaus | Säilytysaika |
|--------|--------|--------------|
| `username` | Kirjautumistunnus | Tilin elinkaari |
| `email` | Sähköpostiosoite | Tilin elinkaari |
| `hashed_password` | PBKDF2-SHA256-hajautusarvo | Tilin elinkaari |
| `role` | Rooli (admin/user) | Tilin elinkaari |
| `created_at` | Luontiaika | Tilin elinkaari |

Käyttäjätilit ovat organisaation sisäisiä — ei kansalaisten henkilötietoja.

### 1.2 Audit-loki

| Kenttä | Kuvaus | Säilytysaika |
|--------|--------|--------------|
| `username` | Toimenpiteen suorittaja | 365 päivää |
| `user_id` | Käyttäjän tunniste | 365 päivää |
| `ip_address` | Lähettäjän IP-osoite | 365 päivää |
| `timestamp` | Toimenpiteen aika | 365 päivää |

### 1.3 AI-järjestelmien tiedot

Järjestelmärekisterin tiedot koskevat organisaatioita ja järjestelmiä, eivät
suoraan luonnollisia henkilöitä. Poikkeus:

- `responsible_person` — voi sisältää henkilön nimen
- `contact_email` — yhteyshenkilön sähköposti

### 1.4 FRIA-arvioinnit

- `assessor` — arvioijan nimi
- Arviointivastaukset voivat sisältää epäsuorasti henkilötietoja

### 1.5 Kansalaispalaute (julkinen rekisteri)

| Kenttä | Kuvaus |
|--------|--------|
| `contact_email` | Valinnainen, kansalainen antaa itse |
| `message` | HTML-sanitoitu viesti (max 2000 merkkiä) |

Kansalaisten henkilötietoja käsitellään minimissään. `contact_email` on
vapaaehtoinen — palautteen voi jättää anonyymisti.

---

## 2. Käsittelyn oikeusperusteet

| Henkilötietoryhmä | Oikeusperuste (GDPR) | Kuvaus |
|-------------------|---------------------|--------|
| Käyttäjätilit | Art. 6(1)(b) — sopimus | Palvelun käyttösopimus |
| Audit-loki | Art. 6(1)(c) — lakisääteinen velvoite | EU AI Act Art. 12, 17 |
| Kansalaispalaute | Art. 6(1)(a) — suostumus | Vapaaehtoinen, rekisteröity antaa itse |
| Yhteyshenkilötiedot | Art. 6(1)(e) — yleinen etu | Julkishallinnon tehtävä (laki julkisista hankinnoista ym.) |

Julkishallinnon kunnille peruste Art. 6(1)(e) on ensisijainen AI-rekisterin
toiminnallisessa käytössä — AI Act ja kunnallislaki velvoittavat julkiset
toimijat läpinäkyvyyteen tekoälyjärjestelmistä.

---

## 3. Rekisterinpitäjän vastuut

Rekisterinpitäjä on järjestelmää käyttävä kunta tai julkinen organisaatio.
Rekisterinpitäjä vastaa:

- Tietosuojaselosteen julkaisemisesta (Art. 13–14)
- Rekisteröityjen oikeuksien toteuttamisesta (Art. 15–22)
- Tietoturvaloukkausten ilmoittamisesta (Art. 33–34)
- Henkilötietojen käsittelyn lainmukaisuudesta

### Tietosuojavastaava (DPO)

Julkisille toimijoille DPO on pakollinen (GDPR Art. 37(1)(a)).
Rekisterinpitäjän on nimettävä ja ilmoitettava DPO Tietosuojavaltuutetulle.

---

## 4. Henkilötietojen käsittelijäsopimus

Jos kunta hankkii AI-rekisterin palveluna kolmannelta osapuolelta
tai ylläpidosta vastaa toimittaja, tarvitaan GDPR Art. 28 -mukainen
käsittelijäsopimus. Sopimuksessa on sovittava vähintään:

- Käsittelyn kohde, luonne, tarkoitus ja kesto
- Henkilötietojen tyyppi ja rekisteröityjen ryhmät
- Rekisterinpitäjän ohjeiden noudattaminen
- Salassapitovelvollisuus
- Tekniset ja organisatoriset suojatoimet (Art. 32)
- Alikäsittelijöiden käyttö ja hyväksyntä
- Avustaminen rekisterinpitäjää oikeuksien toteuttamisessa
- Tietojen poistaminen tai palauttaminen sopimuksen päättyessä
- Auditoinnit ja tarkastukset

**Malli-sopimuksen runko:**

```
HENKILÖTIETOJEN KÄSITTELIJÄSOPIMUS
Rekisterinpitäjä: [Kunta] (Y-tunnus: [x])
Käsittelijä: [Toimittaja] (Y-tunnus: [x])
Päivämäärä: [YYYY-MM-DD]

1. Käsittelyn kohde
   Kuntien AI-rekisteri -sovelluksen ylläpito ja tekninen tuki.

2. Käsiteltävät henkilötiedot
   - Sovelluksen käyttäjätilit (nimi, sähköposti, rooli)
   - Audit-lokitiedot (käyttäjätunniste, IP-osoite, toimenpiteet)

3. Käsittelyn tarkoitus
   Sovelluksen tekninen ylläpito, viankorjaus ja tukipalvelut.

4. Käsittelyn kesto
   Sopimuksen voimassaoloaika.

5. Tekniset suojatoimet
   Käsittelijä sitoutuu noudattamaan tämän asiakirjan kohtia 5.1–5.8.

[Allekirjoitukset]
```

---

## 5. Tietojen säilytysajat

| Tietoryhmä | Säilytysaika | Peruste |
|------------|--------------|---------|
| Käyttäjätili | Työsuhteen/jäsenyyden kesto + 30 päivää | Sopimus |
| Audit-loki | 365 päivää | EU AI Act Art. 12, GDPR Art. 5(1)(e) |
| AI-järjestelmätiedot | Järjestelmän elinkaari + arkistointilaki | Julkinen tehtävä |
| FRIA-arvioinnit | 10 vuotta | EU AI Act Art. 17 (korkean riskin järjestelmät) |
| Kansalaispalaute | 2 vuotta | Tarpeellisuusperiaate |
| Nginx-lokit | 90 päivää | Tietoturvajäljitys |

Tietojen minimointi (Art. 5(1)(c)): tallennetaan vain käsittelyn tarkoitukseen
tarvittavat tiedot. Säilytysajan päätyttyä tiedot poistetaan automaattisesti
tai manuaalisesti tarkistusprosessissa.

---

## 6. Rekisteröidyn oikeudet

### 6.1 Tarkastusoikeus (Art. 15)

Rekisteröity voi pyytää tietoa hänestä tallennetuista henkilötiedoista.

**Toteutus organisaatiolle:**
1. Vastaanota pyyntö kirjallisesti (sähköposti tai lomake)
2. Tarkista henkilöllisyys
3. Hae tiedot tietokannasta:
   ```sql
   -- Käyttäjätiedot
   SELECT id, username, email, role, created_at FROM users WHERE username = ?;
   -- Audit-lokit
   SELECT timestamp, action, entity_type, ip_address FROM audit_log WHERE username = ?;
   ```
4. Toimita tiedot 30 päivän sisällä pyynöstä (Art. 12(3))

### 6.2 Oikeus tietojen oikaisemiseen (Art. 16)

Virheelliset tiedot oikaistaan admin-käyttöliittymän kautta tai suoraan
tietokantaan. Oikaisu kirjautuu audit-lokiin.

### 6.3 Oikeus tietojen poistamiseen (Art. 17)

"Oikeus tulla unohdetuksi" — rajoitukset:

- Audit-lokeja ei voi poistaa ennenaikaisesti (lakisääteinen velvoite,
  EU AI Act Art. 12)
- AI-järjestelmätiedot ovat julkista rekisteriä — poisto vaatii harkintaa

**Poistoprosessi:**
```bash
# Käyttäjätilin anonymisointi (ei poisteta jos audit-viittauksia)
sqlite3 data.db "UPDATE users SET email='', username='poistettu_'||id WHERE id=?;"
# Tai kokonaispoisto jos ei audit-viittauksia:
sqlite3 data.db "DELETE FROM users WHERE id=? AND id NOT IN (SELECT user_id FROM audit_log);"
```

### 6.4 Oikeus käsittelyn rajoittamiseen (Art. 18)

Käyttäjätili voidaan merkitä inaktiiviseksi (`active=false`) rajoittamatta
muuta käsittelyä — käyttöliittymästä admin-toimintona.

### 6.5 Tietojen siirrettävyys (Art. 20)

Sovellus tukee JSON-vientiä admin-toimintona. Käyttäjä voi pyytää
omien tietojensa vientiä. Tuettu formaatti: JSON.

### 6.6 Vastustamisoikeus (Art. 21)

Henkilö voi vastustaa henkilötietojen käsittelyä. Arvioi tapauskohtaisesti
lakisääteisten velvoitteiden (audit-loki) ja rekisteröidyn oikeuksien välillä.

---

## 7. Tietoturvaloukkauksen ilmoittaminen

### GDPR Art. 33 — Ilmoitus valvontaviranomaiselle

**72 tunnin aikakehys** havaitsemisesta.

Ilmoitettava Tietosuojavaltuutetulle (tietosuoja.fi):
- Loukkauksen luonne
- Rekisteröityjen arvioitu lukumäärä
- Henkilötietoryhmät
- Todennäköiset seuraukset
- Toteutetut tai suunnitellut toimenpiteet

**Ilmoituslomake:** https://tietosuoja.fi/tietoturvaloukkaus-ilmoitus

### GDPR Art. 34 — Ilmoitus rekisteröidyille

Ilmoita rekisteröidyille suoraan jos loukkaus aiheuttaa **korkean riskin**
heidän oikeuksille ja vapauksille (esim. salasanavuoto, laajamittainen tietovuoto).

Rekisteröidyn ilmoituksessa mainittava:
- Mitä tapahtui
- Todennäköiset seuraukset
- Suositeltavat toimenpiteet rekisteröidylle

### Sisäinen dokumentointi (Art. 33(5))

Kaikki tietoturvaloukkaukset kirjataan sisäisesti riippumatta vakavuudesta:

```
Päivämäärä: [YYYY-MM-DD]
Havaitsija: [nimi/rooli]
Kuvaus: [mitä tapahtui]
Vaikutukset: [ketkä/mitä tietoja]
Toimenpiteet: [mitä tehtiin]
Viranomainen ilmoitettu: [kyllä/ei, milloin]
```

---

## 8. Sisäänrakennettu tietosuoja (Art. 25)

### Privacy by Design -periaatteet toteutuksessa

| Periaate | Toteutus |
|----------|----------|
| **Tietojen minimointi** | Vain tarpeelliset kentät, `PublicSystemOut` ei sisällä sisäisiä kenttiä |
| **Pseudonymisointi** | API-avaimet SHA256-hajautettu, ei selväkielisinä |
| **Salaus** | Salasanat PBKDF2-SHA256, TLS verkkoliikenteessä |
| **Pääsynhallinta** | RBAC (admin/user/api), organisaatioeristys |
| **Oletuksena tietosuoja** | Tiukat oletusasetukset — ei julkisia kirjautumattomille |
| **Läpinäkyvyys** | Audit-loki kaikista muutoksista |

### Privacy by Default

- Uusi käyttäjä saa `user`-roolin oletuksena (ei admin)
- Kansalaispalautteiden `contact_email` on vapaaehtoinen
- Julkinen rekisteri (`/api/public/register`) paljastaa vain eksplisiittisesti
  julkisiksi merkityt kentät (`PublicSystemOut`-malli)

---

## 9. Käsittelytoimien seloste (Art. 30)

Täytä rekisterinpitäjänä GDPR Art. 30 mukainen seloste:

```
KÄSITTELYTOIMIEN SELOSTE

Rekisterinpitäjä:
  Nimi: [Kunta / organisaatio]
  Y-tunnus: [x]
  Yhteystiedot: [osoite, puhelin, sähköposti]
  Tietosuojavastaava: [nimi, sähköposti]

Päivitetty: [YYYY-MM-DD]

--- Käsittelytoiminto 1: AI-rekisterin käyttäjähallinta ---
Tarkoitus: Pääsynhallinta rekisterisovellukseen
Oikeusperuste: Art. 6(1)(b) — sopimus
Rekisteröityjen ryhmä: Organisaation henkilöstö
Henkilötietoryhmät: Käyttäjätunnus, sähköposti, rooli
Vastaanottajat: Ei luovuteta ulkopuolelle
Siirrot kolmansiin maihin: Ei
Säilytysaika: Työsuhteen kesto + 30 päivää

--- Käsittelytoiminto 2: Toimenpideloki (audit) ---
Tarkoitus: EU AI Act Art. 12 mukainen lokirekisterien ylläpito
Oikeusperuste: Art. 6(1)(c) — lakisääteinen velvoite
Rekisteröityjen ryhmä: Organisaation henkilöstö
Henkilötietoryhmät: Käyttäjätunnus, käyttäjätunniste, IP-osoite, aika
Vastaanottajat: Organisaation järjestelmänvalvoja
Siirrot kolmansiin maihin: Ei
Säilytysaika: 365 päivää

--- Käsittelytoiminto 3: Kansalaispalaute ---
Tarkoitus: Kansalaisten palaute julkisesta algoritmirekisteristä (Art. 49)
Oikeusperuste: Art. 6(1)(a) — suostumus
Rekisteröityjen ryhmä: Kansalaiset (vapaaehtoinen yhteystieto)
Henkilötietoryhmät: Sähköpostiosoite (valinnainen), viesti
Vastaanottajat: Organisaation admin
Siirrot kolmansiin maihin: Ei
Säilytysaika: 2 vuotta
```

---

## 10. Tietosuojaselosteen runko

Julkaise tietosuojaseloste palvelun yhteydessä:

```
TIETOSUOJASELOSTE — Kuntien AI-rekisteri
Päivitetty: [YYYY-MM-DD]

1. Rekisterinpitäjä
   [Kunnan nimi], [osoite], [Y-tunnus]
   Tietosuojavastaava: [nimi, sähköposti]

2. Käsittelyn tarkoitus
   EU AI Act -vaatimustenmukaisuuden hallinta. Palvelu rekisteröi
   kunnan tekoälyjärjestelmät ja mahdollistaa FRIA-arvioinnit.

3. Käsiteltävät henkilötiedot
   - Käyttäjätilit: nimi, sähköposti, rooli
   - Toimenpideloki: käyttäjätunnus, IP-osoite, ajankohta
   - Kansalaispalaute: sähköposti (vapaaehtoinen), viesti

4. Oikeusperusteet
   [ks. kohta 2 yllä]

5. Tietojen säilyttäminen
   [ks. kohta 5 yllä]

6. Rekisteröidyn oikeudet
   Sinulla on oikeus tarkastaa, oikaista, poistaa ja siirtää tietosi.
   Yhteydenotot: [tietosuoja@kunta.fi]

7. Valitusoikeus
   Voit tehdä valituksen Tietosuojavaltuutetulle: tietosuoja.fi

8. Tietojen siirrot
   Henkilötietoja ei siirretä EU/ETA-alueen ulkopuolelle.
```

---

## Viitekehysviitteet

- GDPR Art. 5 — Henkilötietojen käsittelyä koskevat periaatteet
- GDPR Art. 6 — Käsittelyn lainmukaisuus
- GDPR Art. 12–14 — Tiedonantovelvollisuus
- GDPR Art. 15–22 — Rekisteröidyn oikeudet
- GDPR Art. 25 — Sisäänrakennettu tietosuoja
- GDPR Art. 28 — Henkilötietojen käsittelijä
- GDPR Art. 30 — Käsittelytoimien seloste
- GDPR Art. 32 — Käsittelyn turvallisuus
- GDPR Art. 33–34 — Tietoturvaloukkauksen ilmoittaminen
- GDPR Art. 37–39 — Tietosuojavastaava
- EU AI Act Art. 12 — Lokirekisterit
- Tietosuojalaki (1050/2018)
- Hallintolaki (434/2003) § 21 — hyvä tiedonhallintatapa
