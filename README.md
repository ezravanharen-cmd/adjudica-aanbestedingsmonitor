# Adjudica Aanbestedingsmonitor

Dagelijkse monitoring van openbare aanbestedingen in België, Nederland, Luxemburg en Frankrijk (TED, TenderNed, BOAMP, pmp.lu).

- **Draait automatisch** via GitHub Actions op werkdagen (zie `.github/workflows/monitor.yml`). Handmatig starten: tabblad *Actions* › *Aanbestedingsmonitor* › *Run workflow*.
- **Resultaten**: `output/data.json` (dashboard-data) en `data/aanbestedingen.db` (historiek, voorkomt dubbele meldingen).
- **Dashboard**: het online dashboard op claude.ai wordt elke werkdag bijgewerkt met `output/data.json`.
- **Profielen aanpassen**: `config.json` (CPV-codes, trefwoorden, uitsluitingen, Coming up-lijsten). Wijzig het bestand op GitHub; de volgende run gebruikt de nieuwe instellingen.
- **Mailmeldingen**: ontvangers beheer je in het dashboard op claude.ai (knop *Mailmeldingen*). De geplande taak geeft ze door aan `.github/workflows/meldingen.yml`, die `meldingen.py` uitvoert. Nodig als repository secrets: `SMTP_HOST`, `SMTP_PORT` (587 of 465), `SMTP_USER`, `SMTP_PASS`, `MAIL_VAN`.

Alleen Python-standaardbibliotheek, geen extra pakketten.
