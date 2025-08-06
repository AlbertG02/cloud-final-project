# Task Logger

A simple Flask-based task management application with a beautiful web interface, containerized and ready for Kubernetes deployment.

## Quick Start

### Option 1: Local Python Development

#### Prerequisites
- Python 3.11+
- pip (Python package manager)

#### Installation

1. **Clone or download the project files**

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Run the application:**
```bash
python app.py
```

4. **Open your browser and go to:**
```
http://localhost:8000
```

### Option 2: Docker & Kubernetes Deployment (Recommended)

#### Prerequisites Installation

**1. Install Docker**

Follow the official Docker documentation to install Docker for your operating system:

**For all platforms:** Visit [https://docs.docker.com/get-docker/](https://docs.docker.com/get-docker/) and follow the installation guide for your specific OS (Linux, macOS, or Windows).

**2. Install kubectl**

Follow the official Kubernetes documentation to install kubectl for your operating system:

**For all platforms:** Visit [https://kubernetes.io/docs/tasks/tools/](https://kubernetes.io/docs/tasks/tools/) and follow the installation guide for your specific OS (Linux, macOS, or Windows).

**3. Install Minikube**

Follow the official Minikube documentation to install Minikube for your operating system:

**For all platforms:** Visit [https://minikube.sigs.k8s.io/docs/start/](https://minikube.sigs.k8s.io/docs/start/) and follow the installation guide for your specific OS.

#### Running with Kubernetes

**Step 1: Start Minikube**
```bash
# Start Minikube with Docker driver
minikube start --driver=docker

# Verify Minikube is running
minikube status

# Enable Minikube's Docker environment
eval $(minikube docker-env)
```

**Step 2: Build the Docker Image**
```bash
# Navigate to your project directory
cd /path/to/your/cloud-final-project

# Build the Docker image
docker build -t task-logger:latest .
```

**Step 3: Deploy to Kubernetes**
```bash
# Apply the Kubernetes deployment
kubectl apply -f k8s-deployment.yaml

# Apply the Kubernetes service
kubectl apply -f k8s-service.yaml

# Verify the deployment
kubectl get deployments
kubectl get pods
kubectl get services
```

**Step 4: Access the Application**
```bash
# Open the service in your browser
minikube service task-logger-service

# Or get the URL
minikube service task-logger-service --url
```

**Step 5: Verify Everything is Working**
```bash
# Check pod status
kubectl get pods

# Check service status
kubectl get services

# View logs if needed
kubectl logs -l app=task-logger

# Check if the app is responding
curl $(minikube service task-logger-service --url)
```

#### Troubleshooting

**If pods are not running:**
```bash
# Check pod details
kubectl describe pods

# Check pod logs
kubectl logs <pod-name>

# Restart deployment if needed
kubectl rollout restart deployment task-logger
```

**If you can't access the service:**
```bash
# Check if service is properly configured
kubectl describe service task-logger-service

# Check if pods are ready
kubectl get pods -l app=task-logger
```

**To clean up:**
```bash
# Delete the deployment and service
kubectl delete -f k8s-deployment.yaml
kubectl delete -f k8s-service.yaml

# Stop Minikube
minikube stop

# Delete Minikube cluster (optional)
minikube delete
```

## Features

- ✅ Add tasks through a simple web form
- ✅ Mark tasks as completed
- ✅ View task history
- ✅ Delete individual tasks
- ✅ Clear all completed tasks
- 📊 View task statistics

## API Endpoints

- `GET /` - Web interface
- `GET /tasks` - Get all tasks
- `POST /add` - Add new task
- `POST /tasks/<id>/complete` - Complete a task
- `DELETE /tasks/<id>` - Delete a task
- `DELETE /tasks/clear-history` - Clear completed tasks

## Docker (Optional)

```bash
# Build image
docker build -t task-logger:latest .

# Run container
docker run -p 8000:8000 task-logger:latest
```

## Kubernetes (Optional)

```bash
# Start Minikube
minikube start

# Build and deploy
eval $(minikube docker-env)
docker build -t task-logger:latest .
kubectl apply -f k8s-deployment.yaml
kubectl apply -f k8s-service.yaml

# Access the app
minikube service task-logger-service
``` 