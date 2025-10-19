# Multilingual Sentiment Analysis App

This repository contains a simple multilingual sentiment analysis web app using:

- Backend: FastAPI + Hugging Face
- Frontend: Streamlit
- Database: MongoDB Atlas
- Deployment: Docker & Docker Compose

Project structure

sentiment-analysis-app/
├── backend/
├── frontend/
├── docker-compose.yml
├── .env.example
├── .github/workflows/docker.yml
└── README.md

How it works

- The FastAPI backend loads the Hugging Face model on startup and exposes `/analyze` and `/history` endpoints.
- The Streamlit frontend sends text to `/analyze` and shows predictions and history (pulled from `/history`).
- Results are stored in MongoDB Atlas collection `sentiments` in the default database configured by the connection string.

Run locally (Docker)

1. Ensure Docker is installed and running.
2. From the project root run:

```bash
docker-compose up --build
```

3. Open http://localhost:8501 to access the Streamlit UI.

Notes

- The repository contains `.env.example`. Do NOT commit real secrets. Use GitHub repository Secrets to store `MODEL_NAME`, `HUGGINGFACE_TOKEN`, and `MONGO_URI` for the workflow.
- The included GitHub Actions workflow (`.github/workflows/docker.yml`) will read those secrets and create a local `.env` during the workflow run.
- In GitHub Codespaces, forward ports 8501 and 8000 to access the services.
- The backend expects `MODEL_NAME`, `HUGGINGFACE_TOKEN`, and `MONGO_URI` in the environment.

Setting up GitHub Secrets

1. Go to your repository Settings → Secrets → Actions.
2. Add the following secrets:
	- MODEL_NAME
	- HUGGINGFACE_TOKEN
	- MONGO_URI
	- (Optional) DOCKERHUB_USERNAME and DOCKERHUB_TOKEN if you wish to push images to Docker Hub.

# Sentiment_Analysis — Runbook

This repo contains a FastAPI backend and a Streamlit frontend (Docker Compose).

## Prerequisites
- Docker & Docker Compose installed
- (Optional) .env configured with:
  - MONGO_URI
  - MODEL_NAME (default: tabularisai/multilingual-sentiment-analysis)
  - HUGGINGFACE_TOKEN (if using private HF models)

## Run containers (dev)
From repo folder:
```bash
cd /workspaces/Sentiment_Analysis/sentiment-analysis-app

# Build images
docker compose build

# Start all services (backend, frontend, db, ...)
docker compose up -d

# Check running services
docker compose ps
```

## Stop / Restart
```bash
# Stop
docker compose down

# Restart (fast)
docker compose restart

# Rebuild a single service (example: backend)
docker compose build --no-cache backend
docker compose up -d backend
```

## Verify services and open UI
- Backend API (OpenAPI): http://localhost:8000/docs
- Streamlit frontend: http://localhost:8501
Open in host browser:
```bash
"$BROWSER" http://localhost:8501
```

## Logs & debugging
Show recent logs:
```bash
cd /workspaces/Sentiment_Analysis/sentiment-analysis-app
docker compose logs backend --no-color | tail -n 200
docker compose logs frontend --no-color | tail -n 200
```

Follow logs live:
```bash
docker compose logs -f backend --no-color
docker compose logs -f frontend --no-color
```

Reproduce the analyze request:
```bash
curl -v -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"text":"this is a test"}' || true
```

## Where to find detailed error logs
Detailed error and root-cause analysis moved to `error_logs.txt` at the repository root:
`/workspaces/Sentiment_Analysis/error_logs.txt`

## DB persistence
Each /analyze call inserts a document into the `sentiments` collection in the configured MongoDB.

## Commit & push changes
```bash
git add .
git commit -m "Move detailed error to error_logs.txt; update README"
git push origin HEAD
```