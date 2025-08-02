from flask import Flask, request, jsonify, render_template
import json
import os
from datetime import datetime
import uuid

app = Flask(__name__)

# File to store tasks
TASKS_FILE = 'tasks.json'

def load_tasks():
    """Load tasks from JSON file"""
    if os.path.exists(TASKS_FILE):
        with open(TASKS_FILE, 'r') as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    """Save tasks to JSON file"""
    with open(TASKS_FILE, 'w') as f:
        json.dump(tasks, f, indent=2)



@app.route('/')
def web_home():
    """Web interface home page"""
    tasks = load_tasks()
    return render_template('index.html', tasks=tasks, message="", message_type="")

@app.route('/web/add', methods=['POST'])
def web_add_task():
    """Web interface for adding tasks"""
    task_description = request.form.get('task', '').strip()
    
    if not task_description:
        tasks = load_tasks()
        return render_template('index.html', tasks=tasks, message="Task description cannot be empty!", message_type="error")
    
    try:
        tasks = load_tasks()
        
        new_task = {
            'id': str(uuid.uuid4()),
            'task': task_description,
            'created_at': datetime.now().isoformat(),
            'completed': False
        }
        
        tasks.append(new_task)
        save_tasks(tasks)
        
        return render_template('index.html', tasks=tasks, message="Task added successfully!", message_type="success")
        
    except Exception as e:
        tasks = load_tasks()
        return render_template('index.html', tasks=tasks, message=f"Failed to add task: {str(e)}", message_type="error")

@app.route('/web/complete/<task_id>', methods=['POST'])
def web_complete_task(task_id):
    """Web interface for completing tasks"""
    try:
        tasks = load_tasks()
        
        task_index = None
        for i, task in enumerate(tasks):
            if task.get('id') == task_id:
                task_index = i
                break
        
        if task_index is None:
            return render_template('index.html', tasks=tasks, message="Task not found!", message_type="error")
        
        # Mark task as completed
        tasks[task_index]['completed'] = True
        tasks[task_index]['completed_at'] = datetime.now().isoformat()
        save_tasks(tasks)
        
        return render_template('index.html', tasks=tasks, message="Task completed successfully!", message_type="success")
        
    except Exception as e:
        tasks = load_tasks()
        return render_template('index.html', tasks=tasks, message=f"Failed to complete task: {str(e)}", message_type="error")

@app.route('/web/delete/<task_id>', methods=['POST'])
def web_delete_task(task_id):
    """Web interface for deleting tasks"""
    try:
        tasks = load_tasks()
        
        task_index = None
        for i, task in enumerate(tasks):
            if task.get('id') == task_id:
                task_index = i
                break
        
        if task_index is None:
            return render_template('index.html', tasks=tasks, message="Task not found!", message_type="error")
        
        deleted_task = tasks.pop(task_index)
        save_tasks(tasks)
        
        return render_template('index.html', tasks=tasks, message="Task deleted successfully!", message_type="success")
        
    except Exception as e:
        tasks = load_tasks()
        return render_template('index.html', tasks=tasks, message=f"Failed to delete task: {str(e)}", message_type="error")

@app.route('/web/clear-history', methods=['POST'])
def web_clear_history():
    """Web interface for clearing completed tasks history"""
    try:
        tasks = load_tasks()
        
        # Remove all completed tasks
        active_tasks = [task for task in tasks if not task.get('completed', False)]
        save_tasks(active_tasks)
        
        return render_template('index.html', tasks=active_tasks, message="History cleared successfully!", message_type="success")
        
    except Exception as e:
        tasks = load_tasks()
        return render_template('index.html', tasks=tasks, message=f"Failed to clear history: {str(e)}", message_type="error")

@app.route('/add', methods=['POST'])
def add_task():
    """Add a new task"""
    try:
        data = request.get_json()
        
        if not data or 'task' not in data:
            return jsonify({'error': 'Task description is required'}), 400
        
        task_description = data['task'].strip()
        if not task_description:
            return jsonify({'error': 'Task description cannot be empty'}), 400
        
        # Load existing tasks
        tasks = load_tasks()
        
        # Create new task
        new_task = {
            'id': str(uuid.uuid4()),
            'task': task_description,
            'created_at': datetime.now().isoformat(),
            'completed': False
        }
        
        # Add to tasks list
        tasks.append(new_task)
        
        # Save to file
        save_tasks(tasks)
        
        return jsonify({
            'message': 'Task added successfully',
            'task': new_task
        }), 201
        
    except Exception as e:
        return jsonify({'error': f'Failed to add task: {str(e)}'}), 500

@app.route('/tasks', methods=['GET'])
def get_tasks():
    """Get all tasks"""
    try:
        tasks = load_tasks()
        return jsonify({
            'tasks': tasks,
            'count': len(tasks)
        })
    except Exception as e:
        return jsonify({'error': f'Failed to load tasks: {str(e)}'}), 500

@app.route('/tasks/<task_id>/complete', methods=['POST'])
def complete_task(task_id):
    """Complete a specific task by ID"""
    try:
        tasks = load_tasks()
        
        # Find the task with the given ID
        task_index = None
        for i, task in enumerate(tasks):
            if task.get('id') == task_id:
                task_index = i
                break
        
        if task_index is None:
            return jsonify({'error': 'Task not found'}), 404
        
        # Mark task as completed
        tasks[task_index]['completed'] = True
        tasks[task_index]['completed_at'] = datetime.now().isoformat()
        
        # Save updated tasks
        save_tasks(tasks)
        
        return jsonify({
            'message': 'Task completed successfully',
            'completed_task': tasks[task_index]
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Failed to complete task: {str(e)}'}), 500

@app.route('/tasks/<task_id>', methods=['DELETE'])
def delete_task(task_id):
    """Delete a specific task by ID"""
    try:
        tasks = load_tasks()
        
        # Find the task with the given ID
        task_index = None
        for i, task in enumerate(tasks):
            if task.get('id') == task_id:
                task_index = i
                break
        
        if task_index is None:
            return jsonify({'error': 'Task not found'}), 404
        
        # Remove the task
        deleted_task = tasks.pop(task_index)
        
        # Save updated tasks
        save_tasks(tasks)
        
        return jsonify({
            'message': 'Task deleted successfully',
            'deleted_task': deleted_task
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Failed to delete task: {str(e)}'}), 500

@app.route('/tasks/clear-history', methods=['DELETE'])
def clear_history():
    """Clear all completed tasks"""
    try:
        tasks = load_tasks()
        
        # Keep only active tasks
        active_tasks = [task for task in tasks if not task.get('completed', False)]
        
        # Save updated tasks
        save_tasks(active_tasks)
        
        return jsonify({
            'message': 'History cleared successfully',
            'remaining_tasks': len(active_tasks)
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Failed to clear history: {str(e)}'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'Task Logger'})

@app.route('/api', methods=['GET'])
def api_info():
    """API information endpoint"""
    return jsonify({
        'service': 'Task Logger API',
        'version': '1.0.0',
        'endpoints': {
            'POST /add': 'Add a new task (JSON: {"task": "description"})',
            'GET /tasks': 'Get all tasks',
            'POST /tasks/<task_id>/complete': 'Complete a specific task by ID',
            'DELETE /tasks/<task_id>': 'Delete a specific task by ID',
            'DELETE /tasks/clear-history': 'Clear all completed tasks',
            'GET /health': 'Health check'
        }
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True) 