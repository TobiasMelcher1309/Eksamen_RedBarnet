# Projektets struktur

## Hvor skal nye filer placeres?

- `app/api/`: HTTP-routes og request/response-håndtering.
- `app/core/`: fælles konfiguration og adgangskontrol.
- `app/database/`: SQLAlchemy-engine, sessioner og databaseinitialisering.
- `app/machine_learning/`: feature engineering, modeltræning, prediction og SHAP.
- `app/models/`: databaseentiteter.
- `app/schemas/`: Pydantic-schemas til API-kontrakter.
- `tests/`: automatiske tests; hold teststrukturen samlet her.
- `data/`: syntetiske udviklingsdata, aldrig rigtige donoroplysninger.
- `scripts/`: scripts, der køres særskilt, fx import af demodata.
- `.github/workflows/`: GitHub Actions. Mappen skal hedde `.github` for at GitHub genkender workflows.

## Vigtige konventioner

- Hold API-routes tynde; læg churn- og ML-logik i `app/machine_learning/`.
- Læg ikke tests inde i `app/`; alle tests ligger i rodmappen `tests/`.
- Læg ikke hemmeligheder i projektet. Den lokale `.env` er ikke versionsstyret.
- Behold Docker-, Python- og CI-konfigurationsfiler i projektroden, da værktøjerne
  forventer dem dér som standard.
