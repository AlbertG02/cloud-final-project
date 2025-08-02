#!/usr/bin/env python3
"""
Test script for Task Logger API
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_api():
    """Test the Task Logger API endpoints"""
    
    print("🧪 Testing Task Logger API...")
    print("=" * 50)
    
    # Test 1: Root endpoint
    print("\n1. Testing root endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"✅ Root endpoint: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"❌ Root endpoint failed: {e}")
    
    # Test 2: Health check
    print("\n2. Testing health check...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"✅ Health check: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"❌ Health check failed: {e}")
    
    # Test 3: Get initial tasks
    print("\n3. Testing GET /tasks (initial)...")
    try:
        response = requests.get(f"{BASE_URL}/tasks")
        print(f"✅ GET /tasks: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"❌ GET /tasks failed: {e}")
    
    # Test 4: Add a task
    print("\n4. Testing POST /add...")
    try:
        task_data = {"task": "Buy milk"}
        response = requests.post(
            f"{BASE_URL}/add",
            headers={"Content-Type": "application/json"},
            data=json.dumps(task_data)
        )
        print(f"✅ POST /add: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"❌ POST /add failed: {e}")
    
    # Test 5: Add another task
    print("\n5. Testing POST /add (second task)...")
    try:
        task_data = {"task": "Walk the dog"}
        response = requests.post(
            f"{BASE_URL}/add",
            headers={"Content-Type": "application/json"},
            data=json.dumps(task_data)
        )
        print(f"✅ POST /add: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"❌ POST /add failed: {e}")
    
    # Test 6: Get all tasks
    print("\n6. Testing GET /tasks (after adding tasks)...")
    try:
        response = requests.get(f"{BASE_URL}/tasks")
        print(f"✅ GET /tasks: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"❌ GET /tasks failed: {e}")
    
    # Test 7: Test invalid request
    print("\n7. Testing invalid POST /add...")
    try:
        response = requests.post(
            f"{BASE_URL}/add",
            headers={"Content-Type": "application/json"},
            data=json.dumps({"invalid": "data"})
        )
        print(f"✅ Invalid POST /add: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"❌ Invalid POST /add failed: {e}")
    
    # Test 8: Get tasks to find an ID for deletion
    print("\n8. Getting tasks to find an ID for deletion...")
    try:
        response = requests.get(f"{BASE_URL}/tasks")
        tasks = response.json().get('tasks', [])
        if tasks:
            task_id = tasks[0]['id']
            print(f"✅ Found task with ID: {task_id}")
            
            # Test 9: Delete a task
            print("\n9. Testing DELETE /tasks/<task_id>...")
            try:
                response = requests.delete(f"{BASE_URL}/tasks/{task_id}")
                print(f"✅ DELETE /tasks/{task_id}: {response.status_code}")
                print(f"Response: {response.json()}")
            except Exception as e:
                print(f"❌ DELETE /tasks/{task_id} failed: {e}")
            
            # Test 10: Verify task was deleted
            print("\n10. Verifying task was deleted...")
            try:
                response = requests.get(f"{BASE_URL}/tasks")
                print(f"✅ GET /tasks after deletion: {response.status_code}")
                print(f"Response: {response.json()}")
            except Exception as e:
                print(f"❌ GET /tasks after deletion failed: {e}")
        else:
            print("⚠️ No tasks found to delete")
    except Exception as e:
        print(f"❌ Getting tasks for deletion failed: {e}")
    
    # Test 11: Test deleting non-existent task
    print("\n11. Testing DELETE non-existent task...")
    try:
        response = requests.delete(f"{BASE_URL}/tasks/non-existent-id")
        print(f"✅ DELETE non-existent task: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"❌ DELETE non-existent task failed: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 API testing completed!")

if __name__ == "__main__":
    test_api() 