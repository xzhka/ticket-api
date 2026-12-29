<h1 align="center">Support Ticket API</h1>
<p align="center">
  <b>REST API for support tickets, with continuous deployment and observability on Azure</b><br>
  Python 3.12 · FastAPI · PostgreSQL · Docker · Azure Container Apps · GitHub Actions OIDC
</p>
<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/Azure-Container%20Apps-0078D4" alt="Azure Container Apps">
  <img src="https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white" alt="GitHub Actions">
  <img src="https://img.shields.io/badge/IaC-Bicep-orange" alt="Bicep">
  <img src="https://img.shields.io/badge/Observability-OpenTelemetry-purple?logo=opentelemetry&logoColor=white" alt="OpenTelemetry">
</p>

Users can create tickets, add comments, change ticket status, and filter by status.

## Architecture

```
┌─────────────┐      HTTPS (port 443)      ┌─────────────────────────────┐
│   Client    │───────────────────────────>│  Azure Container App        │
│  (curl,     │                            │  ticket-api                 │
│   browser)  │                            │  FastAPI + Uvicorn          │
└─────────────┘                            │  port 8000                  │
                                           └─────────────────────────────┘
                                                     │
                                                     │ DATABASE_URL (psycopg)
                                                     ▼
                                           ┌─────────────────────────────┐
                                           │  PostgreSQL (Azure)         │
                                           │  users / tickets / comments │
                                           └─────────────────────────────┘

Observability: OpenTelemetry -> Application Insights (Performance, Failures, Live Metrics)
CI/CD: GitHub Actions (OIDC) -> ACR -> Container App
IaC: Bicep (main.bicep) — VM, VNet, Bastion, ACR, Key Vault, Container Apps
```

## Features

- Create users (email must be unique)
- Create support tickets linked to a user
- Add comments to a ticket
- Filter tickets by status (open, in_progress, closed)
- Get one ticket together with its user and comments
- Change a ticket's status, with validation of allowed values
- Clear error responses: 400 for bad input, 404 when a ticket is not found
- Parameterized SQL queries to prevent SQL injection
- Automatic interactive API docs at /docs
- Containerized with Docker, deployed to Azure Container Apps
- GitHub Actions OIDC continuous deployment on push to main
- OpenTelemetry instrumentation with Azure Monitor / Application Insights
- Infrastructure as Code with Bicep

## Tech stack

| Layer | Technology |
|---|---|
| API | Python 3.12, FastAPI, Uvicorn |
| Database | PostgreSQL (psycopg 3) |
| Container | Docker, Azure Container Registry (ACR) |
| Hosting | Azure Container Apps (external ingress, target port 8000) |
| CI/CD | GitHub Actions (OIDC federation, azure/login@v2, azure/container-apps-deploy-action@v2) |
| Observability | Azure Monitor OpenTelemetry (azure-monitor-opentelemetry, opentelemetry-instrumentation-fastapi) |
| IaC | Bicep (main.bicep) |
| OS | Linux (Ubuntu on WSL), tested with curl |

## Database

Three tables, defined in schema.sql:

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL
);

CREATE TABLE tickets (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    user_id INT REFERENCES users(id),
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE comments (
    id SERIAL PRIMARY KEY,
    ticket_id INT REFERENCES tickets(id),
    text TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT now()
);
```

- tickets.user_id references users.id
- comments.ticket_id references tickets.id

## API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | /users | Create a user |
| POST | /tickets | Create a ticket |
| GET | /tickets | List tickets (optional ?status=open) |
| GET | /tickets/{id} | Get a ticket with its user and comments |
| PATCH | /tickets/{id} | Change ticket status |
| POST | /tickets/{id}/comments | Add a comment |

Allowed status values: open, in_progress, closed.

## Example requests

Create a user:
```bash
curl -X POST https://ticket-api.wittybay-7188da8d.eastus.azurecontainerapps.io/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Artem","email":"artem@test.com"}'
```
Response:
```json
{"id":1,"name":"Artem","email":"artem@test.com"}
```

Create a ticket:
```bash
curl -X POST https://ticket-api.wittybay-7188da8d.eastus.azurecontainerapps.io/tickets \
  -H "Content-Type: application/json" \
  -d '{"title":"Cannot login","user_id":1}'
```

Close the ticket:
```bash
curl -X PATCH https://ticket-api.wittybay-7188da8d.eastus.azurecontainerapps.io/tickets/1 \
  -H "Content-Type: application/json" \
  -d '{"status":"closed"}'
```

Get the ticket with its comments:
```bash
curl https://ticket-api.wittybay-7188da8d.eastus.azurecontainerapps.io/tickets/1
```

## Error handling

| Status | Meaning |
|---|---|
| 400 | Duplicate email, unknown user (foreign key), or invalid status |
| 404 | Ticket not found |

## Observability screenshots

The API is instrumented with OpenTelemetry and sends telemetry to Azure Application Insights (appinsights-ticket).

| View | What it shows | Screenshot |
|---|---|---|
| Performance | Request duration, server time, slowest endpoints | ![Performance](docs/screenshots/performance.png) |
| Failures | Failed requests, exceptions, dependency failures | ![Failures](docs/screenshots/failures.png) |
| Live Metrics | Real-time request rate, failure rate, duration | ![Live Metrics](docs/screenshots/live-metrics.png) |

*Add screenshots under docs/screenshots/ after generating traffic against the live endpoint.*

## Deployment

### GitHub Actions CD (Day 4)

Triggered on push to main. The workflow:
1. azure/login@v2 — OIDC federation (no client secret)
2. az acr login — authenticate to Azure Container Registry
3. docker build + docker push — build image and push to ACR
4. azure/container-apps-deploy-action@v2 — deploy new image to Container App

### Infrastructure as Code (Day 6)

main.bicep defines:
- Virtual Network + subnets (including AzureBastionSubnet)
- Network Security Group (SSH + port 8000)
- Azure Bastion host
- VM with user-assigned managed identity (mi-vm-lab)
- Azure Container Registry (Basic tier)
- Key Vault (RBAC mode)
- Container Apps environment + Container App
- Application Insights (referenced as existing resource)

Run a what-if before deploying:
```bash
az deployment group what-if -g rg-ticket-lab --template-file main.bicep
```

## Local development

```bash
# Create the database
sudo apt install postgresql
sudo systemctl start postgresql
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'YOUR_PASSWORD';"
sudo -u postgres psql -c "CREATE DATABASE tickets;"
sudo -u postgres psql -d tickets -f schema.sql

# Python environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run
export DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/tickets"
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try the endpoints in the browser.

## Notes

This is a learning project. My main language is C++, and Python is new to me.
I used AI to help write the first version of the API code. I focused on the
database schema, the SQL queries, the Linux setup, testing with curl, and
debugging a request from the API down to the database.

## Possible improvements

- Authentication
- An index on tickets.status
- Automated tests
- Docker Compose local development stack

## Cleanup

To remove all Azure resources created for this lab:

```bash
az group delete -g rg-ticket-lab --yes --no-wait
```

This deletes the resource group and everything inside it: VM, VNet, Bastion,
ACR, Key Vault, Container Apps, Application Insights, and PostgreSQL.
