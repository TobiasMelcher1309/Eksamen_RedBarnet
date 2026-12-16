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

Projektet er organiseret efter ansvar. Applikationskoden ligger samlet i `app/`, mens
API, machine learning, database, datamodeller og fælles konfiguration er adskilt i
underpakker. Test, syntetiske data og GitHub Actions ligger i deres egne mapper.

```text
EksamenKode/
├── app/                         # Selve backend-applikationen
│   ├── api/                     # FastAPI-endpoints
│   ├── core/                    # Konfiguration og API-sikkerhed
│   ├── database/                # Databaseforbindelse og tabeloprettelse
│   ├── machine_learning/        # Churn-model, træning og SHAP-forklaringer
│   ├── models/                  # SQLAlchemy-datamodeller
│   ├── schemas/                 # Pydantic API-schemas
│   └── main.py                  # FastAPI-applikationens startpunkt
├── Dashboard/                  # Medarbejder-dashboard (HTML/CSS/JavaScript)
├── data/                        # Syntetiske CSV-demodata
├── scripts/                     # Dataimport og hjælpeværktøjer
├── tests/                       # Automatiske tests
├── .github/workflows/           # GitHub Actions CI-pipeline
├── Dockerfile                   # API-container
├── Dashboard/Dockerfile         # Nginx-container til dashboardet
├── docker-compose.yml           # Lokal API- og MySQL-opstart
├── Makefile                     # Genveje til udviklingskommandoer
├── pyproject.toml               # Ruff- og pytest-konfiguration
├── requirements.txt             # Applikationsafhængigheder
└── requirements-dev.txt         # Udviklings- og testafhængigheder
```


## Medarbejder-dashboard

Dashboardet er en statisk HTML/CSS/JavaScript-frontend, som serveres af Nginx. Alle
browserkald til `/api/` sendes gennem Nginx til FastAPI. Medarbejderlogin bruger en
HttpOnly sessionscookie; API-nøglen ligger kun i backendens miljøvariabler og sendes
ikke til browseren.

Lokalt bruger dashboard-containeren `API_UPSTREAM=http://api:8000`, så Docker Compose
fortsat fungerer som før. I Azure sættes samme variabel til API-containerappens HTTPS-URL.
Se afsnittet **Azure-deployment** nedenfor.

## 1. Første opsætning

Kopiér `.env.example` til `.env`:

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Ret adgangskoderne i `.env`, så de stemmer med jeres lokale opsætning. Opret også en unik `API_KEY` på mindst 32 tegn (fx med kommandoen `python -c "import secrets; print(secrets.token_urlsafe(32))"`). Brug samme nøgle i de klienter, der skal kalde API’et. Del aldrig nøglen. Hvis MySQL-containeren allerede er initialiseret, skal I beholde de eksisterende databaseoplysninger. MySQL's initialiseringsvariabler ændrer ikke automatisk brugere/adgangskoder i et eksisterende volume.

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


## 6. Indlæs fiktive demo-data

Projektet indeholder 200 fiktive donorer samt tilhørende donationer, aftaler og interaktioner. ML-modellen trænes separat på 500 syntetiske historiske donorforløb. Alle navne, kontaktoplysninger og hændelser er syntetiske og må kun bruges til demo/test.

Når Docker-containere kører, og tabellerne er oprettet, kør fra projektmappen:

```powershell
docker compose exec api python -m scripts.import_synthetic_data
```

Importen er sikker at gentage: eksisterende donor-ID'er genbruges, og manglende donations- og interaktionshændelser tilføjes uden at duplikere allerede importerede rækker. Kontrollér resultatet i API-dokumentationen på http://localhost:8000/docs.

Nye endpoints:

- `GET /api/donors` – hent donorer. Understøtter `limit`, `offset` og `status`.
- `GET /api/donors/{donor_id}` – hent én donor.

Eksempel på filtrering: `http://localhost:8000/api/donors?status=active&limit=20`.

## 7. ZIP og sikkerhed

`.env` er med vilje ikke inkluderet i projektets ZIP. Behold din eksisterende lokale `.env`-fil, og del den aldrig eller læg den på GitHub. `.env.example` er inkluderet som skabelon.


## 8. Mini machine learning-model til churn

Projektet indeholder nu en lille Random Forest-model fra `scikit-learn`. Den bruger
udelukkende de fiktive data i demo-databasen. Modellen lærer at skelne mellem
aktive og opsagte aftaler ud fra adfærd og historik, fx:

- antal og gennemsnitligt beløb af donationer
- tid siden seneste donation
- antal interaktioner og tid siden seneste kontakt
- registrerede klager og betalingspåmindelser
- ændringer i donationsbeløb og udvikling i de seneste donationer
- antal afviste betalinger og ændringer i donationsaftaler (både historiske aftaler og registrerede ændringsinteraktioner)
- donorens anciennitet og donationsfrekvens

### Kør modellen

Genbyg API-containeren, så scikit-learn bliver installeret:

```powershell
docker compose up -d --build
```

Træning og evaluering:

- `POST http://localhost:8000/api/churn/train`
- Åbn `http://localhost:8000/docs`, vælg `POST /api/churn/train`, og tryk **Try it out** og **Execute**.

Se churn-forudsigelser for alle donorer:

- `POST http://localhost:8000/api/churn/predictions` beregner nye churn-sandsynligheder,
  risikoniveauer og SHAP-forklaringer og gemmer resultaterne i `churn_results`.
- `GET http://localhost:8000/api/churn/predictions` henter de senest gemte resultater
  uden at genberegne modellen eller ændre databasen.

Risikoniveauerne er demo-grænser: lav under 35 %, middel fra 35 % til under 65 %,
høj fra 65 %.

### Vigtig faglig afgrænsning

Datasættet indeholder 200 syntetiske donorer, hvor 37 donorer er markeret som
opsagte og 163 som aktive. Det giver os labels, som modellen kan trænes på, og gør
det muligt at demonstrere hele ML-flowet uden adgang til Red Barnets rigtige data.

Det er en prototype og ikke en valideret churn-model. Dataene er små og kunstigt
genererede, og mønstrene i dem er ikke dokumentation for faktisk donoradfærd.
Træningsdataene indeholder overlappende og støjfyldte sammenhænge mellem adfærd og churn-label, så modellen ikke kan løse opgaven ved at følge én fast regel. Evalueringstallene fra et lille holdout-sæt er derfor kun tekniske demonstrationsmål.
En rigtig model kræver flere historiske observationer, en klart defineret
forudsigelseshorisont og validering på data, som modellen ikke har set før.


## SHAP-forklaringer af churn-modellen

Churn-predictions indeholder nu SHAP-baserede forklaringer for hver donor:
- `positive_factors`: features, der ifølge modellens SHAP-værdier øger churn-outputtet.
- `negative_factors`: features, der ifølge modellens SHAP-værdier reducerer churn-outputtet.
- `shap_base_value`: modellens gennemsnitlige churn-output i SHAP-background datasættet.

SHAP-værdierne er bidrag til modellens churn-output (sandsynlighedsskala), ikke selvstændige sandsynligheder. Positive og negative SHAP-værdier forklarer modellens beregning; de er ikke årsagsforklaringer. SHAP-beregningen bruger samme Random Forest-model som prediction-endpointet og et background-sæt af donorfeatures.

Efter opdateringen skal API-containeren bygges igen med `docker compose up -d --build`.


## 9. API-sikkerhed og HTTP-metoder

Alle `/api/*`-endpoints kræver nu en API-nøgle i HTTP-headeren `X-API-Key`.
Nøglen læses fra miljøvariablen `API_KEY` og sendes videre til API-containeren
via Docker Compose. `/health` og `/health/database` er fortsat offentlige
health-checks og bør ikke returnere donoroplysninger.

Eksempel på kald med PowerShell:

```powershell
$headers = @{ "X-API-Key" = "DIN_API_NOEGLE" }
Invoke-RestMethod -Uri "http://localhost:8000/api/donors" -Headers $headers
```

API'et bruger HTTP-metoderne således:
- `GET` læser data og skal ikke starte beregninger eller ændre databasen.
- `POST /api/churn/train` træner og evaluerer modellen.
- `POST /api/churn/predictions` beregner og gemmer nye forudsigelser.
- `GET /api/churn/predictions` læser senest gemte resultater.

Manglende eller forkert API-nøgle giver HTTP 401. Hvis `API_KEY` ikke er
konfigureret eller er kortere end 32 tegn, afviser API'et beskyttede kald med
HTTP 503. Nøglen skal opbevares som en hemmelighed og må ikke hardcodes i
frontend, Git eller Power BI-rapporter, der deles offentligt.

Bemærk: API-nøglen er en enkel adgangskontrol til prototypen. En løsning med
rigtige donoroplysninger bør desuden have brugeridentiteter, rollebaseret adgang,
TLS, audit-logning, nøgle-rotation og en dokumenteret GDPR-/sikkerhedsmodel.


## 9. Donoropfølgning og modelanalyse

Dashboardets **Churn-analyse workflow** viser holdout-målinger, herunder balanced
accuracy, precision, recall, specificity, F1-score og forvekslingsmatrix samt
Random Forest-feature importance. Målingerne er beregnet på et separat udsnit af
de syntetiske træningsdata og er kun demonstrationsmål.

Fra en aktiv donorprofil kan medarbejderen oprette en opfølgningssag. Sagen får en
anbefalet handling baseret på donorens senest gemte risikoniveau. Under **Live
workflow** kan medarbejderen se sagerne, starte behandling og afslutte dem.

API:
- `GET /api/workflow/cases` – hent opfølgningssager.
- `POST /api/workflow/cases` – opret en sag med `{"donor_id": 1}`.
- `PATCH /api/workflow/cases/{case_id}` – opdater status til `open`,
  `in_progress` eller `closed`.

Alle workflow-endpoints kræver `X-API-Key`. Anbefalingerne er beslutningsstøtte
og skal vurderes af en medarbejder; de er ikke automatiske beslutninger.


## Login og medarbejderkonti

Dashboardet bruger individuelle medarbejderkonti. Ved første opstart oprettes en administrator automatisk, hvis `ADMIN_EMAIL` og `ADMIN_PASSWORD` er sat i `.env` (se `.env.example`). Vælg en unik adgangskode på mindst 12 tegn, og del den ikke i kode eller Git.

- Login: `POST /api/auth/login` opretter en signeret, HttpOnly session-cookie.
- Aktuel bruger: `GET /api/auth/me`.
- Logout: `POST /api/auth/logout`.
- Administrator kan oprette konti via dashboardets administrationsfelt eller `POST /api/auth/users`.
- Roller: `admin` og `employee`. Kun administratorer kan oprette og liste brugere.
- Adgangskoder gemmes som scrypt-hashes; de gemmes aldrig i klartekst.
- Browseren sender session-cookien automatisk til API'et, så medarbejderen skal ikke indtaste `API_KEY`.
- Den eksisterende `API_KEY` bevares til service-/direkte API-adgang og bruges til at signere sessioner.

Sessioner udløber efter 8 timer. I et miljø med HTTPS skal `SESSION_COOKIE_SECURE=true` sættes. Dette er en prototypeimplementering; brug HTTPS, stærke hemmeligheder og passende driftskontroller før reel produktion.


## Automatisk test og Docker-build

GitHub Actions kører ved push og pull requests. Workflowen kontrollerer formatering og lint med Ruff, kører Pytest, kontrollerer afhængigheder med pip-audit og bygger både API- og dashboardets Docker-image uden at publicere dem.

Testene dækker blandt andet modeltræning, churn-risikogrænser, donor- og workflow-API, login/session, adgangskontrol, databasemodeller og de syntetiske datasæt. API- og workflowtests bruger en isoleret SQLite-testdatabase, så de ikke ændrer projektets MySQL-data.


### Integrationstest af donoropfølgning

`tests/test_donor_workflow_integration.py` afprøver den samlede medarbejderarbejdsgang med en isoleret SQLite-testdatabase: login, hentning af donoroversigten, oprettelse af en opfølgningssag, visning af sagen, start og afslutning samt kontrol af, at sagen fortsat er gemt i databasen. Testen kontrollerer også, at medarbejderen mister adgang til de beskyttede endpoints efter logout.

Testen anvender syntetiske testoplysninger og ændrer ikke projektets almindelige MySQL-database.


## Azure-deployment (Container Apps)

Projektet deployes som to separate Container Apps: `redbarnet-api` og
`redbarnet-dashboard`. Dashboardet fungerer som en reverse proxy for API-kald, så
browseren bruger samme origin til login, sessionscookie og API.

### 1. Kontrollér API-containeren først

API-containeren skal have disse miljøvariabler konfigureret i Azure (værdierne skal
komme fra jeres egen Azure-database og hemmeligheder):

- `DB_HOST`: Azure MySQL-serverens hostname – **ikke** `db`.
- `DB_PORT`: normalt `3306`.
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`: database og bruger fra jeres MySQL-server.
- `API_KEY`: en tilfældig hemmelig værdi på mindst 32 tegn. Brug samme værdi ved
  genoprettelse af API-containeren, da den også signerer login-sessioner.
- `ADMIN_EMAIL` og `ADMIN_PASSWORD`: første administrator. Adgangskoden skal være
  mindst 12 tegn.
- `SESSION_COOKIE_SECURE`: `true` i Azure, fordi appen tilgås via HTTPS.

API-containerens ingress skal være slået til, acceptere trafik fra internettet, bruge
HTTP og have target port `8000`. Kontrollér derefter disse adresser i browseren:

- `https://<api-app-url>/health` skal returnere `{"status":"ok"}`.
- `https://<api-app-url>/health/database` skal returnere
  `{"status":"ok","database":"connected"}`.
- `https://<api-app-url>/docs` skal vise FastAPI-dokumentationen.

Hvis databasekontrollen fejler, skal databaseforbindelsen rettes, før dashboardet
deployes. At `/docs` virker, beviser ikke i sig selv, at databasen virker.

### 2. Byg og publicér de opdaterede images

GitHub Actions-workflowet bygger og publicerer både API- og dashboard-images til
`redbarnetregistry.azurecr.io` ved push til `main`. Vent på, at workflowet er grønt,
inden Azure opdateres. Workflowet publicerer `latest` og et commit-tag.

### 3. Opret eller opdatér dashboard-containeren

Brug følgende indstillinger i Azure Container App:

- **Name:** `redbarnet-dashboard`
- **Image:** `redbarnetregistry.azurecr.io/red-barnet-dashboard:latest`
- **Registry:** `redbarnetregistry.azurecr.io`
- **Authentication:** ACR Secrets, når admin user er aktiveret, eller en korrekt
  konfigureret managed identity med `AcrPull`.
- **Workload profile:** Consumption.
- **CPU/memory:** `0.5 CPU cores, 1 Gi memory` er tilstrækkeligt til Nginx-dashboardet.
- **Ingress:** Enabled; Accepting traffic from anywhere; HTTP; target port `80`;
  transport Auto; session affinity disabled.
- **Environment variables:** `API_UPSTREAM` = den fulde HTTPS-URL til API-containerappen,
  sæt den til `https://redbarnet-api.delightfulbay-43555a84.norwayeast.azurecontainerapps.io` (uden afsluttende `/`);
  `NGINX_RESOLVER` = `168.63.129.16` (Azure DNS).

Dashboardet skal ikke have databaseoplysninger eller `API_KEY`. Nginx sender kun
API-trafikken videre til API-containeren.

Når dashboard-containeren er oprettet, skal du åbne dens **Application URL**. Du skal
se login-siden. Log ind med `ADMIN_EMAIL` og `ADMIN_PASSWORD` fra API-containerens
miljøvariabler.

### 4. Opdatering efter kodeændringer

Efter et push til `main` bygger GitHub Actions et nyt image. Azure Container Apps
henter ikke nødvendigvis automatisk et nyt image, blot fordi tagget `latest` er ændret.
Opret derfor en ny revision af den relevante Container App, og vælg det opdaterede
image. For dashboardet skal `API_UPSTREAM` bevares. For API'et skal alle database- og
sikkerhedsmiljøvariabler bevares.

### 5. Vigtigt om Express environments

Hvis Container Apps Environment er af typen **Express**, må den ikke bruge
environment-level managed identities eller Azure Monitor-logdestination. Brug den
understøttede logdestination/identitetsopsætning for Express, eller opret et almindeligt
Container Apps Environment, hvis I har brug for de funktioner.
