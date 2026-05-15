# How to Access Kubernetes Dashboard

## Quick Access (Easiest Method)

The dashboard should have opened automatically in your browser. If not, use:

```bash
minikube dashboard
```

This command:
- Starts the dashboard proxy
- Automatically opens your default browser
- Shows the Kubernetes dashboard interface

---

## Alternative Methods

### Method 1: Get the Dashboard URL
```bash
minikube service kubernetes-dashboard -n kubernetes-dashboard --url
```

This gives you a URL like: `http://127.0.0.1:xxxxx` - copy and paste it into your browser.

### Method 2: Access via kubectl proxy
```bash
# Start kubectl proxy
kubectl proxy

# Then open in browser:
# http://localhost:8001/api/v1/namespaces/kubernetes-dashboard/services/http:kubernetes-dashboard:/proxy/
```

---

## What You'll See in the Dashboard

Once the dashboard opens, you'll see:

1. **Overview**: Cluster resources, pods, services
2. **Workloads**: Deployments, Pods, ReplicaSets
3. **Service**: Services, Ingresses
4. **Storage**: Persistent Volumes
5. **Config**: ConfigMaps, Secrets
6. **Cluster**: Nodes, Namespaces

---

## Finding Your Task Logger Application

1. Click **"Workloads"** in the left sidebar
2. Select **"Deployments"**
3. Look for `task-logger` deployment
4. Click on it to see:
   - Replica status
   - Pods running
   - Container images
   - Resource usage

5. Click **"Services"** to see:
   - `task-logger-service`
   - Service type (NodePort/LoadBalancer)
   - Endpoints

---

## Enable Metrics (Optional)

For resource usage graphs and better monitoring:

```bash
minikube addons enable metrics-server
```

Then refresh the dashboard to see CPU/Memory usage charts.

---

## Stopping the Dashboard

- Press `Ctrl+C` in the terminal where `minikube dashboard` is running
- Or just close the browser tab (the proxy will stop automatically)

---

## Troubleshooting

**Dashboard won't open:**
```bash
# Check if Minikube is running
minikube status

# Restart Minikube if needed
minikube stop
minikube start

# Try enabling dashboard again
minikube addons enable dashboard
minikube dashboard
```

**Can't see your pods:**
- Make sure you're in the correct namespace (usually `default`)
- Check namespace dropdown in the top right of dashboard
- Verify pods are running: `kubectl get pods`

---

## Quick Commands Reference

```bash
# Enable dashboard (one-time setup)
minikube addons enable dashboard

# Enable metrics (optional)
minikube addons enable metrics-server

# Start dashboard
minikube dashboard

# Check dashboard status
kubectl get pods -n kubernetes-dashboard

# View dashboard logs (if issues)
kubectl logs -n kubernetes-dashboard -l k8s-app=kubernetes-dashboard
```

---

## Pro Tip: Create a Dashboard Service Account Token (Optional)

For production-like access with proper authentication:

```bash
# Create a service account
kubectl create serviceaccount dashboard-admin -n kubernetes-dashboard

# Create cluster role binding
kubectl create clusterrolebinding dashboard-admin \
  --clusterrole=cluster-admin \
  --serviceaccount=kubernetes-dashboard:dashboard-admin

# Get the token
kubectl -n kubernetes-dashboard create token dashboard-admin
```

Use this token when prompted for authentication in the dashboard.

---

**Note**: For local development with Minikube, the dashboard usually works without authentication. For production clusters, proper authentication is required.
