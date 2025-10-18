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

