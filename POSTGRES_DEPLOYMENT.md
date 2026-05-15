# PostgreSQL Deployment Guide

Your app is now fully configured to use PostgreSQL! Here's how to deploy it.

## ✅ What's Already Configured

- ✅ `app.py` - Uses SQLAlchemy with PostgreSQL
- ✅ `requirements.txt` - Includes PostgreSQL dependencies (psycopg2-binary, SQLAlchemy, flask-sqlalchemy)
- ✅ `k8s-postgres.yaml` - PostgreSQL deployment with secrets, PVC, and service
- ✅ `k8s-deployment.yaml` - Development deployment updated with PostgreSQL env vars
- ✅ `k8s-deployment-production.yaml` - Production deployment updated with PostgreSQL env vars

---

## 🚀 Deployment Steps

### Step 1: Deploy PostgreSQL

```bash
# Deploy PostgreSQL (includes secret, PVC, deployment, and service)
kubectl apply -f k8s-postgres.yaml

# Wait for PostgreSQL to be ready (check pod status)
kubectl get pods -l app=postgres

# Verify PostgreSQL is running
kubectl logs -l app=postgres
```

### Step 2: Build Docker Image

```bash
# Make sure you're in the Minikube Docker environment
eval $(minikube docker-env)

# Build the image
docker build -t task-logger:latest .

# Verify image was created
docker images | grep task-logger
```

### Step 3: Deploy the Application

**For Development:**
```bash
kubectl apply -f k8s-deployment.yaml
kubectl apply -f k8s-service.yaml
```

**For Production:**
```bash
kubectl apply -f k8s-deployment-production.yaml
```

### Step 4: Verify Everything is Working

```bash
# Check all pods are running
kubectl get pods

# Check PostgreSQL pod
kubectl get pods -l app=postgres

# Check application pods
kubectl get pods -l app=task-logger

# Check services
kubectl get services

# View application logs
kubectl logs -l app=task-logger

# Check health endpoint (should show database: connected)
kubectl exec -it $(kubectl get pod -l app=task-logger -o jsonpath='{.items[0].metadata.name}') -- curl http://localhost:8000/health
```

### Step 5: Access the Application

```bash
# Get the service URL
minikube service task-logger-service --url

# Or open in browser
minikube service task-logger-service
```

---

## 🔍 Troubleshooting

### PostgreSQL Pod Not Starting

```bash
# Check pod status
kubectl describe pod -l app=postgres

# Check logs
kubectl logs -l app=postgres

# Check if PVC was created
kubectl get pvc
```

### Application Can't Connect to Database

```bash
# Check if PostgreSQL service exists
kubectl get service postgres-service

# Check if secrets exist
kubectl get secret postgres-secret

# Verify environment variables in pod
kubectl exec -it $(kubectl get pod -l app=task-logger -o jsonpath='{.items[0].metadata.name}') -- env | grep POSTGRES

# Check application logs for connection errors
kubectl logs -l app=task-logger
```

### Database Tables Not Created

The app creates tables automatically on startup. If tables don't exist:

```bash
# Check app logs for database errors
kubectl logs -l app=task-logger | grep -i "error\|exception"

# Restart deployment to trigger table creation
kubectl rollout restart deployment task-logger
```

### Test Database Connection Manually

```bash
# Get PostgreSQL pod name
POSTGRES_POD=$(kubectl get pod -l app=postgres -o jsonpath='{.items[0].metadata.name}')

# Connect to PostgreSQL
kubectl exec -it $POSTGRES_POD -- psql -U taskuser -d tasklogger

# Inside psql, check if tables exist
\dt

# Check tasks table
SELECT * FROM task;

# Exit
\q
```

---

## 📊 Database Credentials

The credentials are stored in the `postgres-secret`:

- **Database**: `tasklogger`
- **User**: `taskuser`
- **Password**: `taskpassword123`
- **Host**: `postgres-service` (internal Kubernetes service name)
- **Port**: `5432`

**Note**: In production, use a stronger password! You can update the secret:

```bash
kubectl create secret generic postgres-secret \
  --from-literal=postgres-password=YOUR_SECURE_PASSWORD \
  --from-literal=postgres-user=taskuser \
  --from-literal=postgres-db=tasklogger \
  --dry-run=client -o yaml | kubectl apply -f -
```

---

## 🔄 Migration from JSON to PostgreSQL

If you had data in the JSON file, you'll need to migrate it. The app now uses PostgreSQL, so:

1. **Old JSON data**: Won't be accessible (app no longer reads tasks.json)
2. **New data**: Will be stored in PostgreSQL database
3. **Multi-pod support**: All pods share the same database!

---

## 📝 Key Configuration Details

### Environment Variables Used by App

The app reads these environment variables (in order of priority):

1. **DATABASE_URL** - Full connection string (if set)
2. **Individual vars** - POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD

Current setup uses individual vars from Kubernetes secrets.

### Connection String Format

If using DATABASE_URL directly:
```
postgresql://taskuser:taskpassword123@postgres-service:5432/tasklogger
```

---

## ✨ Benefits You Now Have

- ✅ **Shared Storage**: All pods can read/write the same data
- ✅ **Horizontal Scaling**: Can scale to multiple replicas safely
- ✅ **ACID Compliance**: Database ensures data consistency
- ✅ **Better Performance**: Indexed queries, optimized for concurrent access
- ✅ **Production Ready**: Industry-standard database solution

---

## 🎯 Quick Command Reference

```bash
# Deploy everything
kubectl apply -f k8s-postgres.yaml
docker build -t task-logger:latest .
kubectl apply -f k8s-deployment-production.yaml

# Check status
kubectl get pods
kubectl get services
kubectl get pvc

# View logs
kubectl logs -l app=postgres
kubectl logs -l app=task-logger

# Access app
minikube service task-logger-service

# Clean up (if needed)
kubectl delete -f k8s-deployment-production.yaml
kubectl delete -f k8s-postgres.yaml
```

---

**You're all set!** Your app is now using PostgreSQL for persistent, scalable storage. 🎉
