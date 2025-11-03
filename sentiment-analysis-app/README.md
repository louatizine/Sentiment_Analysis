# Multilingual Sentiment Analysis App

This repository contains a simple multilingual sentiment analysis web app using:

- **Backend**: FastAPI + Hugging Face Transformers
- **Frontend**: Streamlit
- **Database**: MongoDB Atlas
- **Deployment**: Docker Compose (dev) or Kubernetes/K3d (local cluster)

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

---

## Deploy to Local Kubernetes (K3d)

This section explains how to deploy the app on a **local Kubernetes cluster using K3d** in GitHub Codespaces (no cloud or credit card needed).

### Prerequisites
- K3d and kubectl installed
- Docker running
- `.env` file with `MONGO_URI`, `HUGGINGFACE_TOKEN`, `MODEL_NAME`

### Step-by-Step Deployment

#### 1. Install K3d and kubectl
```bash
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
kubectl version --client
k3d version
```

#### 2. Create K3d cluster with port mappings
```bash
k3d cluster create sentiment-cluster --servers 1 --agents 1 \
  --port "18501:30000@loadbalancer" --port "18000:30001@loadbalancer"
kubectl get nodes
```

**Port mapping**:
- Host `18501` → NodePort `30000` (frontend)
- Host `18000` → NodePort `30001` (backend)

#### 3. Build optimized Docker images
```bash
cd sentiment-analysis-app

# Build backend from optimized Dockerfile
docker build -f backend/Dockerfile.optimized -t backend:latest ./backend

# Build frontend
docker build -t frontend:latest ./frontend

# Verify images
docker images | grep -E "backend|frontend"
```

#### 4. Set up local Docker registry
K3d clusters need images in a registry. Create a local one:

```bash
docker run -d --restart=always -p 5000:5000 --name registry registry:2
docker network connect k3d-sentiment-cluster registry

# Tag and push images to local registry
docker tag backend:latest localhost:5000/backend:latest
docker tag frontend:latest localhost:5000/frontend:latest
docker push localhost:5000/backend:latest
docker push localhost:5000/frontend:latest
```

#### 5. Configure K3s to use insecure registry
K3s needs to trust the HTTP registry:

```bash
# Server node
cat <<EOF | docker exec -i k3d-sentiment-cluster-server-0 sh -c 'cat > /etc/rancher/k3s/registries.yaml'
mirrors:
  "registry:5000":
    endpoint:
      - "http://registry:5000"
configs:
  "registry:5000":
    tls:
      insecure_skip_verify: true
EOF

# Agent node
docker exec k3d-sentiment-cluster-agent-0 mkdir -p /etc/rancher/k3s
cat <<EOF | docker exec -i k3d-sentiment-cluster-agent-0 sh -c 'cat > /etc/rancher/k3s/registries.yaml'
mirrors:
  "registry:5000":
    endpoint:
      - "http://registry:5000"
configs:
  "registry:5000":
    tls:
      insecure_skip_verify: true
EOF

# Restart nodes to apply config
docker restart k3d-sentiment-cluster-server-0 k3d-sentiment-cluster-agent-0
sleep 20
```

#### 6. Create Kubernetes secret from .env
```bash
export $(grep -v '^#' .env | xargs)
kubectl create secret generic app-secret \
  --from-literal=MONGO_URI="${MONGO_URI}" \
  --from-literal=HUGGINGFACE_TOKEN="${HUGGINGFACE_TOKEN}" \
  --from-literal=MODEL_NAME="${MODEL_NAME}"

kubectl get secret app-secret
```

#### 7. Apply Kubernetes manifests
```bash
kubectl apply -f k8s/
kubectl get pods,svc
```

**Expected output**:
```
NAME                            READY   STATUS    RESTARTS   AGE
pod/backend-xxx                 1/1     Running   0          30s
pod/frontend-xxx                1/1     Running   0          30s

NAME                 TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)          AGE
service/backend      NodePort    10.43.x.x       <none>        8000:30001/TCP   30s
service/frontend     NodePort    10.43.x.x       <none>        8501:30000/TCP   30s
```

#### 8. Remove disk pressure taint (if needed)
If pods are stuck in `Pending` with disk pressure errors:

```bash
kubectl taint nodes --all node.kubernetes.io/disk-pressure:NoSchedule-
kubectl delete pods --all
kubectl get pods -w
```

#### 9. Access the application
```bash
# Backend API (Swagger docs)
"$BROWSER" http://localhost:18000/docs

# Frontend (Streamlit UI)
"$BROWSER" http://localhost:18501

# Test API from command line
curl -X POST "http://localhost:18000/analyze" \
  -H "Content-Type: application/json" \
  -d '{"text": "I love this product!", "language": "en"}'
```

#### 10. Verify deployment
```bash
# Check all resources
kubectl get all

# Check pod logs
kubectl logs -l app=backend --tail=50
kubectl logs -l app=frontend --tail=50

# Describe a pod for troubleshooting
kubectl describe pod -l app=backend
```

### Troubleshooting

**Issue**: Pods stuck in `ErrImagePull` or `ImagePullBackOff`
- **Solution**: Verify registry is running and images are pushed:
  ```bash
  docker ps | grep registry
  curl http://localhost:5000/v2/_catalog
  ```

**Issue**: Pods stuck in `Pending` with disk pressure
- **Solution**: Free disk space and remove taint:
  ```bash
  docker system prune -af
  kubectl taint nodes --all node.kubernetes.io/disk-pressure:NoSchedule-
  ```

**Issue**: Pods crash with `Error: secret "app-secret" not found`
- **Solution**: Create the secret (Step 6 above)

**Issue**: Can't access app on localhost:18000 or localhost:18501
- **Solution**: Verify port mappings and cluster status:
  ```bash
  k3d cluster list
  kubectl get svc
  netstat -tuln | grep -E "18000|18501"
  ```

### Cleanup
```bash
# Delete deployments
kubectl delete -f k8s/

# Delete cluster
k3d cluster delete sentiment-cluster

# Remove local registry
docker rm -f registry

# Clean up images
docker system prune -af
```

### Architecture Overview

```
┌─────────────────────────────────────────────────┐
│  GitHub Codespaces (Ubuntu 24.04)              │
│                                                 │
│  ┌───────────────────────────────────────────┐ │
│  │  K3d Cluster (sentiment-cluster)          │ │
│  │                                           │ │
│  │  ┌─────────────┐      ┌────────────────┐ │ │
│  │  │  Backend    │      │   Frontend     │ │ │
│  │  │  Pod        │◄─────┤   Pod          │ │ │
│  │  │  (FastAPI)  │      │   (Streamlit)  │ │ │
│  │  └─────────────┘      └────────────────┘ │ │
│  │        │                      │          │ │
│  │  ┌─────▼──────┐        ┌──────▼────────┐│ │
│  │  │  Service   │        │   Service     ││ │
│  │  │ NodePort   │        │  NodePort     ││ │
│  │  │  :30001    │        │   :30000      ││ │
│  │  └────────────┘        └───────────────┘│ │
│  │                                          │ │
│  └───────────────────────────────────────────┘ │
│         │                        │              │
│    Port 18000              Port 18501           │
│         │                        │              │
└─────────┼────────────────────────┼──────────────┘
          │                        │
          └────────► Browser ◄─────┘
                (localhost:18000 & localhost:18501)
```

**Key Components**:
- **K3d**: Lightweight Kubernetes distribution running in Docker
- **Local Registry**: Docker registry at `registry:5000` for image storage
- **NodePort Services**: Expose backend (30001) and frontend (30000)
- **LoadBalancer**: K3d proxy maps host ports to NodePorts
- **Secrets**: Environment variables stored as Kubernetes secrets