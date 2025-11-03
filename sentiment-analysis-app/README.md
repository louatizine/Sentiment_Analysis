# Multilingual Sentiment Analysis App

![Python](https://img.shields.io/badge/Python-3.10-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688)
![Streamlit](https://img.shields.io/badge/Streamlit-Latest-FF4B4B)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Kubernetes](https://img.shields.io/badge/Kubernetes-K3d-326CE5)
![License](https://img.shields.io/badge/License-MIT-green)

> 🚀 **Now with local Kubernetes deployment using K3d!**

This repository contains a simple multilingual sentiment analysis web app using:

- **Backend**: FastAPI + Hugging Face Transformers
- **Frontend**: Streamlit
- **Database**: MongoDB Atlas
- **Deployment**: Docker Compose (dev) or Kubernetes/K3d (local cluster)

## ✨ Features

- 🌍 **Multilingual Support** - Analyze sentiment in multiple languages
- ⚡ **Fast API** - High-performance backend with async support
- 🎨 **Interactive UI** - Beautiful Streamlit frontend
- 📊 **History Tracking** - Store and retrieve analysis history via MongoDB
- 🐳 **Docker Ready** - Easy deployment with Docker Compose
- ☸️ **Kubernetes Ready** - Deploy to local K3d cluster with auto-healing, load balancing, and horizontal scaling

### Why Kubernetes?

Kubernetes provides production-grade container orchestration with several key benefits:

- **High Availability**: Automatically restarts failed containers and reschedules pods to healthy nodes
- **Auto-Healing**: Monitors application health and replaces unresponsive containers
- **Horizontal Scaling**: Easily scale backend/frontend replicas up or down based on demand
  ```bash
  # Scale backend to 3 replicas for load distribution
  kubectl scale deployment backend --replicas=3
  
  # Scale frontend to 2 replicas
  kubectl scale deployment frontend --replicas=2
  ```
- **Rolling Updates**: Deploy new versions with zero downtime
- **Load Balancing**: Distributes traffic across multiple pod replicas automatically
- **Resource Management**: Set CPU/memory limits and requests for predictable performance
- **Self-Healing**: If a pod crashes or becomes unresponsive, Kubernetes creates a replacement

**Example**: With 3 backend replicas, if one crashes, the other 2 continue serving requests while Kubernetes automatically spins up a replacement—ensuring your API stays available.

## 🚀 Quick Start

### Option 1: Docker Compose (Easiest)
```bash
docker-compose up --build
# Access at http://localhost:8501
```

### Option 2: Local Kubernetes (K3d)
See [Deploy to Local Kubernetes (K3d)](#deploy-to-local-kubernetes-k3d) section below.

## 📋 Project Structure

```
sentiment-analysis-app/
├── backend/              # FastAPI + HuggingFace Transformers
├── frontend/             # Streamlit UI
├── k8s/                  # Kubernetes manifests
├── docker-compose.yml    # Local dev deployment
├── .env.example          # Environment template
└── README.md
```

## 🔧 Configuration

Create a `.env` file with:
```bash
MODEL_NAME=tabularisai/multilingual-sentiment-analysis
HUGGINGFACE_TOKEN=your_token_here  # Optional, for private models
MONGO_URI=mongodb+srv://user:pass@cluster.mongodb.net/dbname
```

**⚠️ Security Note**: Never commit `.env` to version control. Use GitHub Secrets for CI/CD workflows.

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

#### 11. (Optional) Scale for high availability
To demonstrate Kubernetes' auto-healing and load balancing:

```bash
# Scale backend to 3 replicas for redundancy
kubectl scale deployment backend --replicas=3

# Scale frontend to 2 replicas
kubectl scale deployment frontend --replicas=2

# Watch pods come online
kubectl get pods -w

# Test resilience: delete one backend pod and watch Kubernetes recreate it
kubectl delete pod -l app=backend --field-selector=status.phase=Running | head -n 1
kubectl get pods -w  # You'll see a new pod automatically created
```

**Load balancing in action**: When you hit the backend API, Kubernetes' Service automatically distributes requests across all healthy backend pods. No single point of failure!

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

**Issue**: DiskPressure keeps returning (pods Pending/Evicted after a while)
- **Root cause**: The node’s kubelet marks the node with `node.kubernetes.io/disk-pressure` when the filesystem is low on space. Simply removing the taint won’t last if space is still tight.
- **Solution**: Reclaim space and refresh node conditions.
  ```bash
  # 1) Inspect host disk usage
  df -h
  docker system df

  # 2) Aggressively prune unused Docker data on the host
  docker system prune -af

  # 3) Restart k3d nodes so kubelet reevaluates conditions
  docker restart k3d-sentiment-cluster-server-0 k3d-sentiment-cluster-agent-0

  # 4) Remove the taint and recreate pods
  kubectl taint nodes --all node.kubernetes.io/disk-pressure:NoSchedule-
  kubectl delete pods --all

  # 5) Verify nodes are healthy and pods get scheduled
  kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{range .status.conditions[*]}{.type}:{.status} {end}{"\n"}{end}'
  kubectl get pods -o wide
  ```

- Optional: If you still see frequent DiskPressure in very small environments, you can relax kubelet eviction thresholds inside each k3s node. Create `/etc/rancher/k3s/config.yaml` in both the server and agent containers, then restart them:
  ```bash
  # Server node
  docker exec k3d-sentiment-cluster-server-0 sh -lc "mkdir -p /etc/rancher/k3s && \
    printf '%s\n' 'kubelet-arg:' \
    '  - eviction-hard=imagefs.available<1%,nodefs.available<1%,nodefs.inodesFree<1%,memory.available<100Mi' \
    '  - eviction-minimum-reclaim=imagefs.available=1%,nodefs.available=1%' \
    '  - image-gc-high-threshold=99' \
    '  - image-gc-low-threshold=98' \
    > /etc/rancher/k3s/config.yaml"

  # Agent node
  docker exec k3d-sentiment-cluster-agent-0 sh -lc "mkdir -p /etc/rancher/k3s && \
    printf '%s\n' 'kubelet-arg:' \
    '  - eviction-hard=imagefs.available<1%,nodefs.available<1%,nodefs.inodesFree<1%,memory.available<100Mi' \
    '  - eviction-minimum-reclaim=imagefs.available=1%,nodefs.available=1%' \
    '  - image-gc-high-threshold=99' \
    '  - image-gc-low-threshold=98' \
    > /etc/rancher/k3s/config.yaml"

  # Restart nodes to apply kubelet args
  docker restart k3d-sentiment-cluster-server-0 k3d-sentiment-cluster-agent-0
  ```

- Optional: Prune unused images inside the k3s nodes to clear containerd imagefs quickly:
  ```bash
  docker exec k3d-sentiment-cluster-agent-0 sh -lc 'crictl rmi --prune || true; ctr -n k8s.io images prune -a || true'
  docker exec k3d-sentiment-cluster-server-0 sh -lc 'crictl rmi --prune || true; ctr -n k8s.io images prune -a || true'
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