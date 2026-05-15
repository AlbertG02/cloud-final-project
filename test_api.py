#!/usr/bin/env python3
"""API tests using Flask test client and an in-memory SQLite database."""

import os
import unittest

os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ.pop('ADMIN_USERNAME', None)
os.environ.pop('ADMIN_PASSWORD', None)

from app import app, db, User  # noqa: E402


class TestTaskAPI(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def register(self, username, password):
        return self.client.post('/auth/register', json={'username': username, 'password': password})

    def login(self, username, password):
        return self.client.post('/auth/login', json={'username': username, 'password': password})

    def test_health_public(self):
        r = self.client.get('/health')
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertEqual(body.get('status'), 'healthy')

    def test_tasks_require_auth(self):
        r = self.client.get('/tasks')
        self.assertEqual(r.status_code, 401)

    def test_crud_and_dependencies(self):
        self.register('alice', 'password123')
        self.login('alice', 'password123')

        r = self.client.post('/add', json={'task': 'First'})
        self.assertEqual(r.status_code, 201)
        tid1 = r.get_json()['task']['id']

        r = self.client.post('/add', json={'task': 'Second'})
        self.assertEqual(r.status_code, 201)
        tid2 = r.get_json()['task']['id']

        r = self.client.post(f'/tasks/{tid2}/dependencies', json={'prerequisite_task_id': tid1})
        self.assertEqual(r.status_code, 201)

        r = self.client.post(f'/tasks/{tid2}/complete')
        self.assertEqual(r.status_code, 409)

        r = self.client.post(f'/tasks/{tid1}/complete')
        self.assertEqual(r.status_code, 200)

        r = self.client.post(f'/tasks/{tid2}/complete')
        self.assertEqual(r.status_code, 200)

        r = self.client.put(f'/tasks/{tid2}', json={'task': 'Second updated'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()['task']['task'], 'Second updated')

        r = self.client.get(f'/tasks/{tid2}')
        self.assertEqual(r.status_code, 200)

        r = self.client.delete(f'/tasks/{tid2}/dependencies/{tid1}')
        self.assertEqual(r.status_code, 200)

        r = self.client.delete(f'/tasks/{tid2}')
        self.assertEqual(r.status_code, 200)

    def test_user_isolation(self):
        self.register('u1', 'password123')
        self.register('u2', 'password123')
        self.login('u1', 'password123')
        r = self.client.post('/add', json={'task': 'Secret'})
        tid = r.get_json()['task']['id']

        self.login('u2', 'password123')
        r = self.client.get(f'/tasks/{tid}')
        self.assertEqual(r.status_code, 404)

    def test_admin_sees_all_tasks(self):
        with self.app.app_context():
            admin = User(id='admin-id-1', username='admin', role='admin')
            admin.set_password('adminpass12')
            db.session.add(admin)
            db.session.commit()

        self.register('bob', 'password123')
        self.login('bob', 'password123')
        r = self.client.post('/add', json={'task': 'Bob only'})
        self.assertEqual(r.status_code, 201)
        bid = r.get_json()['task']['id']

        self.login('admin', 'adminpass12')
        r = self.client.get('/tasks')
        self.assertEqual(r.status_code, 200)
        ids = [t['id'] for t in r.get_json()['tasks']]
        self.assertIn(bid, ids)


if __name__ == '__main__':
    unittest.main()
