# Task Logger

A simple Flask-based task management application with a beautiful web interface.

## Quick Start

### Prerequisites
- Python 3.11+
- pip (Python package manager)

### Installation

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