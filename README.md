## ------------------------------------------- GAI-BRUG ------------------------------------------- ##
På grund af vores begrænsede erfaring med Python er størstedelen af koden i dette projekt blevet udviklet med hjælp fra generativ AI. Vi har benyttet modellerne GPT-6 Luna og Claude Sonnet 5.5 som hjælpeværktøjer i udviklingsprocessen.

Efter hver generering af kode har vi gennemgået ændringerne under Changes i Visual Studios Source Control, for at sikre, at de foreslåede ændringer ikke utilsigtet påvirkede eller ødelagde eksisterende funktionalitet. Denne fremgangsmåde har givet os mulighed for løbende at forholde os kritisk til AI-genereret kode.

Vi har opbygget løsningen ved hjælp af Docker og udviklet og testet den lokalt, inden vi migrerede den til Azure. Her har vi importeret vores data og etableret en kørende løsning bestående af et API, et dashboard og en SQL-database. Gennem hele projektforløbet har vi anvendt Ruff, Pytest, pip-audit og Docker-builds til at kvalitetssikre løsningen. Derudover har vi fortløbende udført manuelle tests for at kontrollere forbindelsen og samspillet mellem dashboardet, API'et og databasen.

Undervejs har vi oplevet en række udfordringer i forbindelse med anvendelsen af generativ AI. Et konkret eksempel var arbejdet med at forbedre vores deployment-pipeline, så den automatisk opdaterer container-images for både API'et og dashboardet ved deployment til Azure. I første omgang resulterede vores prompt i, at GPT-6 Luna foreslog en løsning, som næsten fordoblede antallet af filer i projektet. Ved at præcisere vores prompt og tydeliggøre, at ændringen skulle foretages i den eksisterende pipeline, lykkedes det efterfølgende at opnå den ønskede funktionalitet med få linjers ændringer i den eksisterende ci.yml-fil.

Vi har undervejs været nødt til manuelt at fejlfinde og rette problemer, som opstod i forbindelse med implementeringen af AI-genereret kode. Det har været tydeligt, at generativ AI ikke altid leverer korrekte eller optimale løsninger i første forsøg. Vi har derfor erfaret, også som forventet, at det kræver en kritisk tilgang, præcise instruktioner og en grundig efterfølgende kontrol at anvende AI som et udviklingsværktøj.

## GITHUB LINK ##
https://github.com/TobiasMelcher1309/Eksamen_RedBarnet.git

## ---- LINKS TIL LØSNING I CLOUD ---- ##

# API
https://redbarnet-api.delightfulbay-43555a84.norwayeast.azurecontainerapps.io/docs
(Se bilag for API-key)

# Dashboard
https://redbarnet-dashboard.delightfulbay-43555a84.norwayeast.azurecontainerapps.io/
(Se bilag for E-mail & Adgangskode)

## Red Barnet Churn

Red Barnet Churn er en prototype, der viser donoroplysninger, bruger ML algoritme til at beregne en estimeret churn risiko og hjælper medarbejdere med at planlægge opfølgning.

Churn betyder her risikoen for, at en donor stopper sine donationer. Projektets data og model er kun til demonstration.

## Sådan fungerer projektet

- *Dashboardet* er den side, medarbejderen bruger.
- *API'et* henter og gemmer oplysninger og beregner churn-scores.
- *Databasen* gemmer donorer, beregninger og opfølgningssager.

Modellen bruger syntetiske historiske data til at beregne en risikoscore for aktive donorer. Medarbejderen kan se resultatet og oprette en opfølgningssag.

## Start projektet på din computer

Du skal have Docker Desktop installeret. Trinene herunder er til Windows PowerShell.

### 1. Opret indstillingsfilen

Åbn PowerShell i projektmappen. Lav en .env fil fra skabelonen *.env.example*:

*powershell*
Copy-Item .env.example .env


Åbn `.env`, og vælg værdier til:

- `API_KEY`: en privat, tilfældig nøgle på mindst 32 tegn.
- `ADMIN_EMAIL` og `ADMIN_PASSWORD`: login til den første administratorkonto. Adgangskoden skal være mindst 12 tegn.
- `DB_PASSWORD` og `DB_ROOT_PASSWORD`: adgangskoder til den lokale database.

### 2. Start projektet

Kør denne kommando fra projektmappen:

*powershell*
docker compose up -d --build

Første opstart kan tage lidt tid. Projektet starter databasen, API'et og dashboardet. API'et opretter selv databasens tabeller og den første administrator.

### 3. Indlæs demodata

Når projektet er startet, skal de fiktive donorer indlæses:

*powershell*
docker compose exec api python -m scripts.import_synthetic_data

Kommandoen lægger også eksempler på donationer, aftaler og kontakt ind.

### 4. Log ind

Åbn [http://localhost:8501](http://localhost:8501), og log ind med `ADMIN_EMAIL` og `ADMIN_PASSWORD` fra `.env`.

Du kan åbne API'ets tekniske dokumentation på [http://localhost:8000/docs](http://localhost:8000/docs).

## Brug dashboardet

1. Vælg en donor i oversigten for at se profilen.
2. Under **Machine Learning** kan du vælge **Træn modellen** for at se en evaluering. **Kør ny churn-analyse** træner modellen, beregner scores og gemmer dem i databasen.
3. Opret en opfølgningssag fra en donorprofil, og følg sagen under **Donoropfølgning**.

## Stop projektet

Stop tjenesterne med:

*powershell*
docker compose down

Databasen gemmes, når projektet stoppes. Start det igen med `docker compose up -d`.

## Om resultaterne

Alle donoroplysninger er syntetiske. Modellen demonstrerer, hvordan en beregning kan fungere, men dens scores er ikke pålidelige nok vurderinger af virkelige donorer.
