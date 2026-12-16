# Medarbejder-dashboard (HTML, CSS og JavaScript)

Dashboardet er en statisk frontend bygget med HTML, CSS og JavaScript og serveres af
Nginx på port 80. Browseren kalder API'et via samme origin (`/api/...`), og Nginx
videresender kald til den adresse, der er angivet i `API_UPSTREAM`.

## Lokal kørsel

Fra projektroden køres:

```powershell
docker compose up -d --build
```

Åbn derefter http://localhost:8501. Docker Compose sætter automatisk
`API_UPSTREAM=http://api:8000`.

## Azure Container Apps

Sæt miljøvariablerne `API_UPSTREAM` til API-appens fulde HTTPS-URL, fx
`https://redbarnet-api.delightfulbay-43555a84.norwayeast.azurecontainerapps.io`, og `NGINX_RESOLVER` til
`168.63.129.16` (Azure DNS).
Dashboardets ingress skal være aktiveret med HTTP target port `80`.

API'et skal have fungerende databaseforbindelse, `API_KEY` på mindst 32 tegn og
`SESSION_COOKIE_SECURE=true`. Dashboardet skal ikke have databaseoplysninger eller
API-nøgle. Se hovedprojektets README under **Azure-deployment** for den fulde
opsætningsrækkefølge.
