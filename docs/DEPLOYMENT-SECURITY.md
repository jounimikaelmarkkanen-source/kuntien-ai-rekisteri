# Kuntien AI-rekisteri — Tuotantokäyttöönoton tietoturvaohje

Versio: 1.0.0 | Päivitetty: 2026-03-19

Tämä ohje on tarkoitettu kuntien IT-henkilöstölle, jotka ottavat
AI-rekisterin käyttöön tuotantoympäristössä.

---

## 1. Ympäristömuuttujat — pakollinen tarkistuslista

Aseta kaikki seuraavat muuttujat ennen tuotantokäyttöönottoa.
Kopioi `.env.production.example` → `.env` ja täytä arvot.

### Kriittiset — sovellus kieltäytyy käynnistymästä ilman näitä

```bash
# JWT-salaisuus — generoi komennolla:
openssl rand -hex 32
AIR_JWT_SECRET=<64-merkkinen hex-merkkijono>

# Admin-salasana — vaihda heti ensimmäisen kirjautumisen jälkeen
AIR_ADMIN_PASSWORD=<vahva salasana, min 12 merkkiä>

# Tuotantomerkintä — estää hot-reload ja sallii JWT-salaisuuden tarkistuksen
AIR_RELOAD=false
```

### Tärkeät — aseta oikein

```bash
# Palvelin kuuntelee vain localhost:ssa (reverse proxy edessä)
AIR_HOST=127.0.0.1
AIR_PORT=8000

# Tietokantapolku — käytä ehdotonta polkua
AIR_DATABASE_PATH=/var/lib/kuntien-ai-rekisteri/data.db

# Organisaatiotiedot
AIR_ORG_NAME=Tampereen kaupunki
AIR_ORG_MUNICIPALITY=Tampere

# Swagger UI pois käytöstä tuotannossa (huomio: vaatii koodimuutoksen, ks. alla)
AIR_DOCS_ENABLED=false
```

### Sähköpostiasetusten tarkistus

```bash
AIR_SMTP_HOST=smtp.kunta.fi
AIR_SMTP_PORT=587
AIR_SMTP_USER=ai-rekisteri@kunta.fi
AIR_SMTP_PASSWORD=<salasana>
AIR_SMTP_FROM=ai-rekisteri@kunta.fi
AIR_SMTP_ENABLED=true
```

### Ympäristömuuttujaviitteet

| Muuttuja | Oletusarvo | Tuotantoarvo |
|----------|------------|--------------|
| `AIR_JWT_SECRET` | `change-me-in-production` | Satunnainen 32+ tavua |
| `AIR_ADMIN_PASSWORD` | `admin` | Vahva salasana |
| `AIR_RELOAD` | `true` | `false` |
| `AIR_HOST` | `127.0.0.1` | `127.0.0.1` |
| `AIR_DATABASE_PATH` | `data/kuntien-ai-rekisteri.db` | Ehdoton polku |

---

## 2. HTTPS ja TLS

HTTPS on **pakollinen** kaikessa tuotantokäytössä. Sovellus itsessään pyörii
HTTP:n yli localhosteissa — TLS terminoidaan reverse proxyssä.

### Let's Encrypt -sertifikaatti (Certbot)

```bash
# Ubuntu/Debian
apt install certbot python3-certbot-nginx
certbot --nginx -d ai-rekisteri.kunta.fi

# Automaattinen uusinta
systemctl enable --now certbot.timer
```

### TLS-minimivaatimukset

- TLS-versio: TLS 1.2 tai uudempi (TLS 1.3 suositellaan)
- Salakirjoituspaketit: AEAD-paketit (AES-GCM, ChaCha20-Poly1305)
- HSTS: `max-age=31536000; includeSubDomains`

```nginx
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:DHE-RSA-AES128-GCM-SHA256;
ssl_prefer_server_ciphers off;
ssl_session_cache shared:SSL:10m;
ssl_session_timeout 1d;
```

---

## 3. Nginx reverse proxy -konfiguraatio

Tallenna tiedostoon `/etc/nginx/sites-available/kuntien-ai-rekisteri.conf`:

```nginx
server {
    listen 80;
    server_name ai-rekisteri.kunta.fi;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name ai-rekisteri.kunta.fi;

    ssl_certificate     /etc/letsencrypt/live/ai-rekisteri.kunta.fi/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/ai-rekisteri.kunta.fi/privkey.pem;

    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers off;

    # Turvaotsikot
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'none';" always;
    add_header Permissions-Policy "geolocation=(), microphone=(), camera=(), payment=()" always;

    # Piilota API-dokumentaatio tuotannossa
    location /docs { return 404; }
    location /redoc { return 404; }
    location /openapi.json { return 404; }

    # Tiedostolatauksen kokorajoitus (nginx-taso)
    client_max_body_size 11M;

    # Proxy FastAPI:lle
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeout-asetukset
        proxy_read_timeout 300s;
        proxy_connect_timeout 10s;
        proxy_send_timeout 60s;
    }
}
```

```bash
ln -s /etc/nginx/sites-available/kuntien-ai-rekisteri.conf /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
```

### Vaihtoehto: Caddy

```caddy
ai-rekisteri.kunta.fi {
    reverse_proxy 127.0.0.1:8000
    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
        Referrer-Policy "strict-origin-when-cross-origin"
        -Server
    }
    # Piilota API-dokumentaatio
    respond /docs 404
    respond /redoc 404
    respond /openapi.json 404
}
```

---

## 4. Systemd-palveluyksikkö

Luo tiedosto `/etc/systemd/system/kuntien-ai-rekisteri.service`:

```ini
[Unit]
Description=Kuntien AI-rekisteri
After=network.target

[Service]
Type=simple
User=ai-rekisteri
Group=ai-rekisteri
WorkingDirectory=/opt/kuntien-ai-rekisteri
EnvironmentFile=/etc/kuntien-ai-rekisteri/env
ExecStart=/opt/kuntien-ai-rekisteri/.venv/bin/python -m backend.app
Restart=on-failure
RestartSec=5s

# Tietoturva-rajoitukset
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/var/lib/kuntien-ai-rekisteri
ProtectHome=true

[Install]
WantedBy=multi-user.target
```

```bash
# Luo käyttäjä ja hakemistot
useradd -r -s /bin/false ai-rekisteri
mkdir -p /var/lib/kuntien-ai-rekisteri
chown ai-rekisteri:ai-rekisteri /var/lib/kuntien-ai-rekisteri
chmod 750 /var/lib/kuntien-ai-rekisteri

# Aseta ympäristömuuttujat (suojattu tiedosto)
mkdir -p /etc/kuntien-ai-rekisteri
cp .env /etc/kuntien-ai-rekisteri/env
chown root:ai-rekisteri /etc/kuntien-ai-rekisteri/env
chmod 640 /etc/kuntien-ai-rekisteri/env

systemctl daemon-reload
systemctl enable --now kuntien-ai-rekisteri
```

---

## 5. Tietokannan varmuuskopiointi

SQLite-tietokanta on yksittäinen tiedosto — varmuuskopiointi on suoraviivaista.

### Päivittäinen varmuuskopio (cron)

```bash
# /etc/cron.d/kuntien-ai-rekisteri-backup
0 3 * * * ai-rekisteri /opt/kuntien-ai-rekisteri/scripts/backup.sh
```

```bash
#!/bin/bash
# /opt/kuntien-ai-rekisteri/scripts/backup.sh
set -euo pipefail

DB_PATH="/var/lib/kuntien-ai-rekisteri/data.db"
BACKUP_DIR="/var/backups/kuntien-ai-rekisteri"
DATE=$(date +%Y-%m-%d)
BACKUP_FILE="$BACKUP_DIR/data-$DATE.db"

mkdir -p "$BACKUP_DIR"

# SQLite online-varmuuskopio (turvallinen myös käynnissä olevalle tietokannalle)
sqlite3 "$DB_PATH" ".backup $BACKUP_FILE"

# Pakkaa
gzip "$BACKUP_FILE"

# Poista yli 30 päivää vanhat varmuuskopiot
find "$BACKUP_DIR" -name "*.db.gz" -mtime +30 -delete

echo "Varmuuskopio luotu: $BACKUP_FILE.gz"
```

### Varmuuskopion salaus

```bash
# Salaa varmuuskopio GPG-avaimella
gpg --recipient tietoturva@kunta.fi --encrypt "$BACKUP_FILE.gz"
# Siirrä salattu varmuuskopio ulkoiseen sijaintiin
rsync -az "$BACKUP_DIR/" varmuuskopio-palvelin:/backups/ai-rekisteri/
```

---

## 6. Lokinhallinta

### Sovelluksen lokit

Sovellus kirjoittaa lokit standarditulosteeseen (stdout), jotka systemd tallentaa
journald:iin.

```bash
# Seuraa live-lokeja
journalctl -u kuntien-ai-rekisteri -f

# Hae virhemerkinnät
journalctl -u kuntien-ai-rekisteri -p err --since "24 hours ago"
```

### Audit-loki tietokannassa

Kaikki merkittävät toimenpiteet kirjataan `audit_log`-tauluun tietokannassa.
Haku adminina käyttöliittymästä tai suoraan:

```bash
sqlite3 /var/lib/kuntien-ai-rekisteri/data.db \
  "SELECT timestamp, username, action, entity_type, entity_id, ip_address
   FROM audit_log ORDER BY timestamp DESC LIMIT 50;"
```

### Lokien säilytysaika

- Sovelluksen lokit (journald): min 90 päivää
- Audit-loki tietokannassa: min 365 päivää (GDPR Art. 5(1)(e) tietojen minimointi)
- Nginx-lokit: 90 päivää

---

## 7. Monitorointi ja hälytykset

### Terveystarkistus

```bash
# Yksinkertainen cron-monitorointi
*/5 * * * * curl -sf http://127.0.0.1:8000/health || \
  systemctl restart kuntien-ai-rekisteri && \
  echo "AI-rekisteri käynnistetty uudelleen $(date)" | mail -s "ALERT" admin@kunta.fi
```

### Nginx-lokkien seuranta epäilyttävästä toiminnasta

```bash
# Kirjautumisyritykset viimeisen tunnin aikana
grep "POST /api/auth/login" /var/log/nginx/access.log | \
  awk '{print $1}' | sort | uniq -c | sort -rn | head -20
```

### Suositellut hälytykset

| Tapahtuma | Kynnysarvo | Toimenpide |
|-----------|------------|------------|
| Kirjautumisvirheet | >10 / minuutti yhdestä IP:stä | Hälytys + harkitse IP-esto |
| HTTP 500 -virheet | >5 / minuutti | Hälytys, tarkista lokit |
| Levytilan käyttö | >80 % | Hälytys, puhdista varmuuskopiot |
| TLS-sertifikaatti | <30 päivää voimassaoloa | Automaattinen uusinta (Certbot) |

---

## 8. Päivitys- ja korjausprosessi

### Python-riippuvuuksien päivitys

```bash
# Tarkista haavoittuvuudet
pip install pip-audit
pip-audit -r requirements.txt

# Päivitä riippuvuudet
pip install --upgrade -r requirements.txt
# Testaa ja käynnistä uudelleen
systemctl restart kuntien-ai-rekisteri
```

### Järjestelmäpäivitykset

```bash
# Ubuntu/Debian — tietoturvapäivitykset automaattisesti
dpkg-reconfigure -plow unattended-upgrades
```

### Päivityskalenteri

| Toimenpide | Tiheys |
|------------|--------|
| Python-riippuvuuksien tietoturvapäivitykset | Kuukausittain |
| Järjestelmäpäivitykset | Viikoittain (automaattinen) |
| TLS-sertifikaatin uusinta | Automaattinen (Certbot) |
| Salasanojen vaihtotarkistus | Vuosittain |
| Tietoturva-auditointi | Vuosittain tai merkittävien muutosten yhteydessä |

---

## 9. Poikkeamien hallinta (Incident Response)

### Luokittelu

| Taso | Kuvaus | Esimerkki |
|------|--------|-----------|
| P1 Kriittinen | Välitön uhka datalle tai palvelulle | Tietomurto, palvelu alhaalla |
| P2 Vakava | Merkittävä vaikutus turvallisuuteen | Haavoittuvuus tuotannossa |
| P3 Kohtalainen | Rajoitettu vaikutus | Kirjautumisyrityksiä, lokiepäselvyys |
| P4 Vähäinen | Ei välitöntä uhkaa | Vanhentunut riippuvuus |

### P1/P2 -toimintaohje

1. **Eristä** — sammuta palvelu tarvittaessa: `systemctl stop kuntien-ai-rekisteri`
2. **Dokumentoi** — kirjaa havainto, aika, oireet
3. **Ilmoita** — tietoturvavastaava + tietosuojavastaava (DPO) välittömästi
4. **Arvioi laajuus** — tarkista audit-lokit ja nginx-lokit
5. **Korjaa** — poikkitiiminen korjaus, testaus
6. **Ilmoita viranomaisille** tarvittaessa (GDPR Art. 33: 72h raja tietomurroista)
7. **Raportoi** — sisäinen jälkianalyysi 5 arkipäivän sisällä

### GDPR-tietomurtoilmoitus (Art. 33)

Jos poikkeama koskee henkilötietoja:

- Ilmoita Tietosuojavaltuutetulle (tietosuoja.fi) **72 tunnin sisällä** havaitsemisesta
- Ilmoita rekisteröidyille henkilöille jos riski on korkea (Art. 34)
- Kirjaa kaikki tietomurrot sisäisesti riippumatta vakavuudesta (Art. 33(5))

---

## 10. Käyttöoikeuksien hallinta

### Periaatteet

- **Vähimmäisoikeus**: jokaisella käyttäjällä vain tarvittavat oikeudet
- **Erillisyys**: admin-tunnus ei päivittäiskäytössä
- **Tarkistus**: käyttöoikeudet tarkistetaan henkilöstömuutosten yhteydessä

### Tarkistuslista käyttöönotolle

- [ ] Oletus-admin-salasana vaihdettu
- [ ] Jokaisella käyttäjällä henkilökohtainen tunnus
- [ ] API-avaimille kuvaavat nimet ja minimiscopet
- [ ] Poistuneiden henkilöiden tunnukset poistettu käytöstä
- [ ] Adminit tarkistettu — vain tarvittavat henkilöt

---

## 11. Tuotantokäyttöönottotarkistuslista

Suorita ennen käyttöönottoa:

- [ ] `AIR_JWT_SECRET` asetettu satunnaisella arvolla (`openssl rand -hex 32`)
- [ ] `AIR_ADMIN_PASSWORD` vaihdettu oletuksesta
- [ ] `AIR_RELOAD=false`
- [ ] `AIR_HOST=127.0.0.1` (ei `0.0.0.0`)
- [ ] `AIR_DATABASE_PATH` ehdoton polku, hakemisto olemassa
- [ ] HTTPS käytössä (TLS-sertifikaatti voimassa)
- [ ] Nginx-konfiguraatio testattu (`nginx -t`)
- [ ] HTTP-turvaotsikot asetettu nginx:ssä (`curl -I https://...`)
- [ ] Swagger UI piilotettu nginx:ssä
- [ ] Varmuuskopiointi testattu ja palautus varmennettu
- [ ] Systemd-palvelu käynnistyy automaattisesti (`systemctl is-enabled`)
- [ ] Loki-monitorointi käynnissä
- [ ] Tietoturva-auditointi tehty
- [ ] GDPR-tietosuojaselosteet ajan tasalla
