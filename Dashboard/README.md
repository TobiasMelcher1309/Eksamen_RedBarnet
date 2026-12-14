# Medarbejder-dashboard (HTML, CSS og JavaScript)

Dashboardet er en statisk frontend bygget med almindelig HTML, CSS og JavaScript. Det
serveres af en lille Nginx-container på port 8501 og kalder FastAPI på port 8000.

## Start
Fra projektroden køres `docker compose up -d --build`. Åbn derefter
http://localhost:8501. Indtast samme API-nøgle som `API_KEY` i `.env`.

Nøglen gemmes kun i JavaScript-hukommelsen under den aktuelle sidevisning og
skrives ikke til localStorage, cookies eller kildefiler. Den deles ikke med andre
brugere automatisk. Dette er stadig en prototype med en fælles API-nøgle, ikke
et individuelt login- eller rettighedssystem.

Dashboardet bruger `GET /api/donors`, `GET /api/churn/predictions`,
`POST /api/churn/predictions` og `POST /api/churn/train`.
