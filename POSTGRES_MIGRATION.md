# PostgreSQL Migration Guide - Brief

## Quick Overview

Replace JSON file storage with PostgreSQL database.

---

## 1. Update Dependencies

Add to `requirements.txt`:
```
Flask==3.0.0
psycopg2-binary==2.9.9
SQLAlchemy==2.0.23
```

Install: `pip install -r requirements.txt`

---

## 2. Update app.py

### Replace load_tasks() and save_tasks() with database code:

```python
from flask_sqlalchemy import SQLAlchemy
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 
    'postgresql://user:password@postgres-service:5432/tasklogger')
db = SQLAlchemy(app)

class Task(db.Model):
    id = db.Column(db.String(36), primary_key=True)
    task = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime, nullable=True)

# Create tables on startup
with app.app_context():
    db.create_all()

def load_tasks():
    """Load tasks from PostgreSQL"""
    return [{
        'id': t.id,
        'task': t.task,
        'created_at': t.created_at.isoformat(),
        'completed': t.completed,
        'completed_at': t.completed_at.isoformat() if t.completed_at else None
    } for t in Task.query.all()]

def save_tasks(tasks):
    """Not needed - tasks saved individually via model"""
    pass

# Update add_task to use db
@app.route('/add', methods=['POST'])
def add_task():
    data = request.get_json()
    if not data or 'task' not in data:
        return jsonify({'error': 'Task description is required'}), 400
    
    new_task = Task(
        id=str(uuid.uuid4()),
        task=data['task'].strip(),
        completed=False
    )
    db.session.add(new_task)
    db.session.commit()
    return jsonify({'message': 'Task added', 'task': {...}}), 201
```

---

## 3. Kubernetes PostgreSQL Setup

### Create `k8s-postgres.yaml`:
```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-pvc
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    spec:
      containers:
      - name: postgres
        image: postgres:15
        env:
        - name: POSTGRES_DB
          value: tasklogger
        - name: POSTGRES_USER
          value: user
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: password
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
      volumes:
      - name: postgres-storage
        persistentVolumeClaim:
          claimName: postgres-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: postgres-service
spec:
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
```

### Create secret:
```bash
kubectl create secret generic postgres-secret \
  --from-literal=password=your-secure-password
```

---

## 4. Update Deployment

Add to your `k8s-deployment-production.yaml`:
```yaml
env:
- name: DATABASE_URL
  value: "postgresql://user:$(POSTGRES_PASSWORD)@postgres-service:5432/tasklogger"
- name: POSTGRES_PASSWORD
  valueFrom:
    secretKeyRef:
      name: postgres-secret
      key: password
```

---

## Benefits

✅ **Multi-pod support** - Shared database across replicas  
✅ **ACID compliance** - Data consistency  
✅ **Better performance** - Indexed queries  
✅ **Scalability** - Handles concurrent access  
✅ **Production-ready** - Industry standard  

---

## Quick Deploy

```bash
# 1. Create secret
kubectl create secret generic postgres-secret --from-literal=password=mypassword

# 2. Deploy PostgreSQL
kubectl apply -f k8s-postgres.yaml

# 3. Update app.py with SQLAlchemy code

# 4. Rebuild Docker image
docker build -t task-logger:latest .

# 5. Deploy updated app
kubectl apply -f k8s-deployment-production.yaml
```

---

**That's it!** Your app will now use PostgreSQL instead of JSON files.
