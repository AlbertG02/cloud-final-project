from flask import Flask, request, jsonify, render_template, redirect, url_for, flash, session, g
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from werkzeug.security import generate_password_hash, check_password_hash
import os
from datetime import datetime, timezone


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)
import uuid

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-change-me')

# Database configuration
database_url = os.environ.get('DATABASE_URL')
if not database_url:
    db_user = os.environ.get('POSTGRES_USER', 'taskuser')
    db_password = os.environ.get('POSTGRES_PASSWORD', 'taskpassword')
    db_host = os.environ.get('POSTGRES_HOST', 'localhost')
    db_port = os.environ.get('POSTGRES_PORT', '5432')
    db_name = os.environ.get('POSTGRES_DB', 'tasklogger')
    database_url = f'postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'

app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

PUBLIC_ENDPOINTS = frozenset({
    'login', 'register', 'health_check', 'api_info', 'static',
    'auth_register', 'auth_login', 'auth_logout',
})


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')  # 'user' | 'admin'

    def set_password(self, raw: str) -> None:
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)


class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.String(36), primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    task = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    completed = db.Column(db.Boolean, nullable=False, default=False)
    completed_at = db.Column(db.DateTime, nullable=True)
    owner = db.relationship('User', backref=db.backref('tasks', lazy=True))

    def direct_prerequisite_ids(self):
        return [
            row.prerequisite_task_id
            for row in TaskDependency.query.filter_by(task_id=self.id).all()
        ]

    def to_dict(self, include_owner=False):
        data = {
            'id': self.id,
            'task': self.task,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed': self.completed,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'user_id': self.user_id,
            'prerequisite_task_ids': self.direct_prerequisite_ids(),
        }
        if include_owner and self.owner:
            data['owner_username'] = self.owner.username
        return data


class TaskDependency(db.Model):
    __tablename__ = 'task_dependencies'
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = db.Column(db.String(36), db.ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False, index=True)
    prerequisite_task_id = db.Column(db.String(36), db.ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False, index=True)

    __table_args__ = (
        db.UniqueConstraint('task_id', 'prerequisite_task_id', name='uq_task_prerequisite'),
    )


def init_db():
    with app.app_context():
        db.create_all()
        _bootstrap_admin()


def _bootstrap_admin():
    username = os.environ.get('ADMIN_USERNAME')
    password = os.environ.get('ADMIN_PASSWORD')
    if not username or not password:
        return
    if User.query.filter_by(username=username).first():
        return
    admin = User(id=str(uuid.uuid4()), username=username, role='admin')
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()


def get_session_user():
    uid = session.get('user_id')
    if not uid:
        return None
    return db.session.get(User, uid)


def task_accessible(task, user):
    if not task or not user:
        return False
    return user.role == 'admin' or task.user_id == user.id


def all_transitive_prerequisite_ids(task_id, acc=None):
    if acc is None:
        acc = set()
    for row in TaskDependency.query.filter_by(task_id=task_id).all():
        pid = row.prerequisite_task_id
        if pid not in acc:
            acc.add(pid)
            all_transitive_prerequisite_ids(pid, acc)
    return acc


def would_create_dependency_cycle(task_id, prerequisite_task_id):
    if task_id == prerequisite_task_id:
        return True
    prereqs_of_prereq = all_transitive_prerequisite_ids(prerequisite_task_id)
    return task_id in prereqs_of_prereq


def incomplete_prerequisites(task):
    blocked = []
    for row in TaskDependency.query.filter_by(task_id=task.id).all():
        pre = db.session.get(Task, row.prerequisite_task_id)
        if pre and not pre.completed:
            blocked.append(pre.id)
    return blocked


def load_tasks_for_user(user):
    try:
        if user.role == 'admin':
            q = Task.query
        else:
            q = Task.query.filter_by(user_id=user.id)
        tasks = q.order_by(Task.created_at.desc()).all()
        return [t.to_dict(include_owner=user.role == 'admin') for t in tasks]
    except Exception as e:
        app.logger.error('Error loading tasks: %s', e)
        return []


def _is_api_path(path):
    if path == '/add':
        return True
    if path.startswith('/tasks'):
        return True
    return False


@app.before_request
def authenticate_request():
    g.current_user = get_session_user()
    if request.endpoint is None:
        return None
    if request.endpoint in PUBLIC_ENDPOINTS:
        return None
    if request.method == 'OPTIONS':
        return None

    if g.current_user:
        return None

    if _is_api_path(request.path):
        return jsonify({'error': 'Authentication required'}), 401
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if g.current_user:
        return redirect(url_for('web_home'))
    if request.method == 'GET':
        return render_template('login.html')
    username = (request.form.get('username') or '').strip()
    password = request.form.get('password') or ''
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        flash('Invalid username or password', 'error')
        return render_template('login.html'), 401
    session['user_id'] = user.id
    session['role'] = user.role
    flash('Signed in successfully', 'success')
    return redirect(url_for('web_home'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if g.current_user:
        return redirect(url_for('web_home'))
    if request.method == 'GET':
        return render_template('register.html')
    username = (request.form.get('username') or '').strip()
    password = request.form.get('password') or ''
    if not username or len(password) < 8:
        flash('Username required and password must be at least 8 characters', 'error')
        return render_template('register.html'), 400
    if User.query.filter_by(username=username).first():
        flash('Username already taken', 'error')
        return render_template('register.html'), 409
    user = User(id=str(uuid.uuid4()), username=username, role='user')
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    flash('Account created — please sign in', 'success')
    return redirect(url_for('login'))


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    flash('Signed out', 'success')
    return redirect(url_for('login'))


# --- JSON auth (same session cookie; use e.g. curl -c/-b after POST /auth/login) ---

@app.route('/auth/register', methods=['POST'])
def auth_register():
    data = request.get_json() or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    if not username or len(password) < 8:
        return jsonify({'error': 'Username required; password min 8 characters'}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'Username already taken'}), 409
    user = User(id=str(uuid.uuid4()), username=username, role='user')
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify({'message': 'User registered', 'username': user.username}), 201


@app.route('/auth/login', methods=['POST'])
def auth_login():
    data = request.get_json() or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid credentials'}), 401
    session['user_id'] = user.id
    session['role'] = user.role
    return jsonify({
        'message': 'Logged in',
        'user': {'id': user.id, 'username': user.username, 'role': user.role},
    })


@app.route('/auth/logout', methods=['POST'])
def auth_logout():
    session.clear()
    return jsonify({'message': 'Logged out'})


@app.route('/auth/me', methods=['GET'])
def auth_me():
    if not g.current_user:
        return jsonify({'error': 'Authentication required'}), 401
    u = g.current_user
    return jsonify({'id': u.id, 'username': u.username, 'role': u.role})


# --- Web UI ---

@app.route('/')
def web_home():
    tasks = load_tasks_for_user(g.current_user)
    return render_template(
        'index.html',
        tasks=tasks,
        user=g.current_user,
    )


@app.route('/web/add', methods=['POST'])
def web_add_task():
    task_description = request.form.get('task', '').strip()
    if not task_description:
        flash('Task description cannot be empty!', 'error')
        return redirect(url_for('web_home'))
    try:
        new_task = Task(
            id=str(uuid.uuid4()),
            user_id=g.current_user.id,
            task=task_description,
            completed=False,
        )
        db.session.add(new_task)
        db.session.commit()
        flash('Task added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Failed to add task: {e}', 'error')
    return redirect(url_for('web_home'))


@app.route('/web/tasks/<task_id>/edit', methods=['POST'])
def web_edit_task(task_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        flash('Task not found', 'error')
        return redirect(url_for('web_home'))
    body = (request.form.get('task') or '').strip()
    if not body:
        flash('Task description cannot be empty', 'error')
        return redirect(url_for('web_home'))
    try:
        task.task = body
        db.session.commit()
        flash('Task updated', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Update failed: {e}', 'error')
    return redirect(url_for('web_home'))


@app.route('/web/tasks/<task_id>/dependency', methods=['POST'])
def web_add_dependency(task_id):
    task = db.session.get(Task, task_id)
    prereq_id = (request.form.get('prerequisite_task_id') or '').strip()
    if not task_accessible(task, g.current_user) or not prereq_id:
        flash('Invalid task or prerequisite', 'error')
        return redirect(url_for('web_home'))
    pre = db.session.get(Task, prereq_id)
    if not task_accessible(pre, g.current_user):
        flash('Prerequisite task not found', 'error')
        return redirect(url_for('web_home'))
    if g.current_user.role != 'admin' and pre.user_id != task.user_id:
        flash('Tasks must belong to the same user', 'error')
        return redirect(url_for('web_home'))
    if would_create_dependency_cycle(task_id, prereq_id):
        flash('That dependency would create a cycle', 'error')
        return redirect(url_for('web_home'))
    exists = TaskDependency.query.filter_by(task_id=task_id, prerequisite_task_id=prereq_id).first()
    if exists:
        flash('Dependency already exists', 'error')
        return redirect(url_for('web_home'))
    try:
        db.session.add(TaskDependency(task_id=task_id, prerequisite_task_id=prereq_id))
        db.session.commit()
        flash('Dependency added', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Failed: {e}', 'error')
    return redirect(url_for('web_home'))


@app.route('/web/tasks/<task_id>/dependency/<prereq_id>/delete', methods=['POST'])
def web_remove_dependency(task_id, prereq_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        flash('Task not found', 'error')
        return redirect(url_for('web_home'))
    row = TaskDependency.query.filter_by(task_id=task_id, prerequisite_task_id=prereq_id).first()
    if not row:
        flash('Dependency not found', 'error')
        return redirect(url_for('web_home'))
    try:
        db.session.delete(row)
        db.session.commit()
        flash('Dependency removed', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Failed: {e}', 'error')
    return redirect(url_for('web_home'))


@app.route('/web/complete/<task_id>', methods=['POST'])
def web_complete_task(task_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        flash('Task not found!', 'error')
        return redirect(url_for('web_home'))
    blocked = incomplete_prerequisites(task)
    if blocked:
        flash('Complete prerequisite tasks first', 'error')
        return redirect(url_for('web_home'))
    try:
        task.completed = True
        task.completed_at = utcnow()
        db.session.commit()
        flash('Task completed successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Failed to complete task: {e}', 'error')
    return redirect(url_for('web_home'))


@app.route('/web/delete/<task_id>', methods=['POST'])
def web_delete_task(task_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        flash('Task not found!', 'error')
        return redirect(url_for('web_home'))
    try:
        db.session.delete(task)
        db.session.commit()
        flash('Task deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Failed to delete task: {e}', 'error')
    return redirect(url_for('web_home'))


@app.route('/web/clear-history', methods=['POST'])
def web_clear_history():
    try:
        if g.current_user.role == 'admin':
            deleted_count = Task.query.filter_by(completed=True).delete()
        else:
            deleted_count = Task.query.filter_by(completed=True, user_id=g.current_user.id).delete()
        db.session.commit()
        flash(f'History cleared! Removed {deleted_count} completed task(s).', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Failed to clear history: {e}', 'error')
    return redirect(url_for('web_home'))


# --- JSON API ---

@app.route('/add', methods=['POST'])
def add_task():
    data = request.get_json()
    if not data or 'task' not in data:
        return jsonify({'error': 'Task description is required'}), 400
    task_description = data['task'].strip()
    if not task_description:
        return jsonify({'error': 'Task description cannot be empty'}), 400
    try:
        new_task = Task(
            id=str(uuid.uuid4()),
            user_id=g.current_user.id,
            task=task_description,
            completed=False,
        )
        db.session.add(new_task)
        db.session.commit()
        return jsonify({'message': 'Task added successfully', 'task': new_task.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to add task: {e}'}), 500


@app.route('/tasks', methods=['GET'])
def get_tasks():
    try:
        tasks = load_tasks_for_user(g.current_user)
        return jsonify({'tasks': tasks, 'count': len(tasks)})
    except Exception as e:
        return jsonify({'error': f'Failed to load tasks: {e}'}), 500


@app.route('/tasks/<task_id>', methods=['GET'])
def get_task(task_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        return jsonify({'error': 'Task not found'}), 404
    return jsonify({'task': task.to_dict(include_owner=g.current_user.role == 'admin')})


@app.route('/tasks/<task_id>', methods=['PUT', 'PATCH'])
def update_task(task_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        return jsonify({'error': 'Task not found'}), 404
    data = request.get_json() or {}
    try:
        if 'task' in data:
            desc = (data.get('task') or '').strip()
            if not desc:
                return jsonify({'error': 'task cannot be empty'}), 400
            task.task = desc
        if 'completed' in data:
            want = bool(data['completed'])
            if want and not task.completed:
                blocked = incomplete_prerequisites(task)
                if blocked:
                    return jsonify({'error': 'Prerequisites not completed', 'blocked_by': blocked}), 409
                task.completed = True
                task.completed_at = utcnow()
            elif not want and task.completed:
                task.completed = False
                task.completed_at = None
        db.session.commit()
        return jsonify({'message': 'Task updated', 'task': task.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/tasks/<task_id>/complete', methods=['POST'])
def complete_task(task_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        return jsonify({'error': 'Task not found'}), 404
    blocked = incomplete_prerequisites(task)
    if blocked:
        return jsonify({'error': 'Prerequisites not completed', 'blocked_by': blocked}), 409
    try:
        task.completed = True
        task.completed_at = utcnow()
        db.session.commit()
        return jsonify({'message': 'Task completed successfully', 'completed_task': task.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to complete task: {e}'}), 500


@app.route('/tasks/<task_id>', methods=['DELETE'])
def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        return jsonify({'error': 'Task not found'}), 404
    deleted = task.to_dict()
    try:
        db.session.delete(task)
        db.session.commit()
        return jsonify({'message': 'Task deleted successfully', 'deleted_task': deleted})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to delete task: {e}'}), 500


@app.route('/tasks/<task_id>/dependencies', methods=['POST'])
def add_task_dependency(task_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        return jsonify({'error': 'Task not found'}), 404
    data = request.get_json() or {}
    prereq_id = (data.get('prerequisite_task_id') or '').strip()
    if not prereq_id:
        return jsonify({'error': 'prerequisite_task_id required'}), 400
    pre = db.session.get(Task, prereq_id)
    if not task_accessible(pre, g.current_user):
        return jsonify({'error': 'Prerequisite task not found'}), 404
    if g.current_user.role != 'admin' and pre.user_id != task.user_id:
        return jsonify({'error': 'Tasks must belong to the same owner'}), 403
    if would_create_dependency_cycle(task_id, prereq_id):
        return jsonify({'error': 'Dependency would create a cycle'}), 409
    if TaskDependency.query.filter_by(task_id=task_id, prerequisite_task_id=prereq_id).first():
        return jsonify({'error': 'Dependency already exists'}), 409
    try:
        dep = TaskDependency(task_id=task_id, prerequisite_task_id=prereq_id)
        db.session.add(dep)
        db.session.commit()
        return jsonify({'message': 'Dependency added', 'task': task.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/tasks/<task_id>/dependencies/<prereq_id>', methods=['DELETE'])
def remove_task_dependency(task_id, prereq_id):
    task = db.session.get(Task, task_id)
    if not task_accessible(task, g.current_user):
        return jsonify({'error': 'Task not found'}), 404
    row = TaskDependency.query.filter_by(task_id=task_id, prerequisite_task_id=prereq_id).first()
    if not row:
        return jsonify({'error': 'Dependency not found'}), 404
    try:
        db.session.delete(row)
        db.session.commit()
        return jsonify({'message': 'Dependency removed', 'task': task.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/tasks/clear-history', methods=['DELETE'])
def clear_history():
    try:
        if g.current_user.role == 'admin':
            deleted_count = Task.query.filter_by(completed=True).delete()
            remaining = Task.query.filter_by(completed=False).count()
        else:
            deleted_count = Task.query.filter_by(completed=True, user_id=g.current_user.id).delete()
            remaining = Task.query.filter_by(completed=False, user_id=g.current_user.id).count()
        db.session.commit()
        return jsonify({
            'message': 'History cleared successfully',
            'deleted_count': deleted_count,
            'remaining_tasks': remaining,
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to clear history: {e}'}), 500


@app.route('/health', methods=['GET'])
def health_check():
    try:
        db.session.execute(text('SELECT 1'))
        return jsonify({
            'status': 'healthy',
            'service': 'Task Logger',
            'database': 'connected',
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'service': 'Task Logger',
            'database': 'disconnected',
            'error': str(e),
        }), 503


@app.route('/api', methods=['GET'])
def api_info():
    return jsonify({
        'service': 'Task Logger API',
        'version': '2.0.0',
        'auth': 'Session cookie after POST /auth/login or web /login',
        'endpoints': {
            'POST /auth/register': 'Register (JSON)',
            'POST /auth/login': 'Login (JSON, sets session)',
            'POST /auth/logout': 'Logout',
            'GET /auth/me': 'Current user',
            'POST /add': 'Create task',
            'GET /tasks': 'List tasks (own; admin sees all)',
            'GET /tasks/<id>': 'Get one task',
            'PUT /tasks/<id>': 'Update description and/or completed',
            'POST /tasks/<id>/complete': 'Mark complete (blocked if prereqs open)',
            'DELETE /tasks/<id>': 'Delete task',
            'POST /tasks/<id>/dependencies': '{"prerequisite_task_id": "..."}',
            'DELETE /tasks/<id>/dependencies/<prereq_id>': 'Remove dependency',
            'DELETE /tasks/clear-history': 'Delete completed (scoped by role)',
            'GET /health': 'Health check',
        },
    })


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8000, debug=True)
