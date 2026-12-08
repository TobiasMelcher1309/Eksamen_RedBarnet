# Red Barnet Churn

Backend- og databaseprojekt til Red Barnets churn-prototype.

## Teknologi

- Python 3.12
- FastAPI
- MySQL 8.4
- SQLAlchemy 2
- Docker Compose
- Pytest og Ruff

## Projektstruktur

```text
EksamenKode/
├── app/
│   ├── api/             # API-endpoints
│   ├── database/        # Engine, sessioner og tabeloprettelse
│   ├── models/          # SQLAlchemy-databasemodeller
│   ├── schemas/         # Pydantic-schemas (API-kontrakter)
│   ├── services/        # Forretningslogik
│   ├── config.py        # Miljøkonfiguration
│   └── main.py          # FastAPI-applikation
├── data/                # Lokale, ikke-følsomme testdata
├── scripts/             # Engangsscripts og dataimport
├── tests/               # Automatiske tests
├── .github/workflows/   # CI-workflows
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── pyproject.toml
└── requirements*.txt
```

## 1. Første opsætning

Kopiér `.env.example` til `.env`:

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Ret adgangskoderne i `.env`, så de stemmer med jeres lokale opsætning. Hvis MySQL-containeren allerede er initialiseret, skal I beholde de eksisterende databaseoplysninger. MySQL's initialiseringsvariabler ændrer ikke automatisk brugere/adgangskoder i et eksisterende volume.

## 2. Start database og API

```powershell
docker compose up -d --build
docker compose ps
```

API'et er tilgængeligt på:

- http://localhost:8000
- http://localhost:8000/docs
- http://localhost:8000/health
- http://localhost:8000/health/database

MySQL Workbench forbinder fortsat til `127.0.0.1:3307` med den databasebruger og adgangskode, der står i jeres `.env`.

## 3. Opret tabeller

Når databasen er healthy, opret tabellerne med:

```powershell
docker compose exec api python -m app.database.init_db
```

Kommandoen opretter tabellerne, hvis de ikke allerede findes. Den sletter ikke eksisterende data.

## 4. Lokal Python-udvikling (valgfrit)

Hvis I kører FastAPI direkte fra VS Code i stedet for Docker, skal `DB_HOST` i `.env` ændres til `127.0.0.1` (port 3307). Når API'et kører inde i Docker, skal `DB_HOST` være `db` og porten `3306`.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

## 5. Kvalitetskontrol

```powershell
ruff format .
ruff check .
pytest
pip-audit -r requirements.txt
```

## Vigtigt om databaseændringer

`Base.metadata.create_all()` er fint til den første prototypeopsætning. Når tabellerne skal ændres over tid, bør I indføre Alembic-migrationer, så databaseændringer kan versionsstyres.

## Data og GDPR

Brug kun syntetiske/fiktive donoroplysninger i udviklingsmiljøet. Beskyt `.env`, begræns adgang, og dokumentér formål, opbevaring og sletning af personoplysninger, før løsningen anvendes med rigtige donordata.
