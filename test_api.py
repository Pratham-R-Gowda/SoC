import sys
sys.path.insert(0, r'D:\AINOC')

from agent.intake.api import app
import uvicorn
import threading
import time

# Start the API in a background thread
def run_api():
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")

thread = threading.Thread(target=run_api, daemon=True)
thread.start()
time.sleep(2)  # Wait for server to start

import requests

# Test health endpoint
print("Test 1: Health endpoint")
try:
    r = requests.get("http://127.0.0.1:8000/healthz", timeout=5)
    print(f"  Status: {r.status_code}")
    print(f"  Body: {r.text[:200]}")
except Exception as e:
    print(f"  Error: {e}")

# Test readiness endpoint
print("Test 2: Readiness endpoint")
try:
    r = requests.get("http://127.0.0.1:8000/readyz", timeout=5)
    print(f"  Status: {r.status_code}")
    print(f"  Body: {r.text[:200]}")
except Exception as e:
    print(f"  Error: {e}")

# Test alert endpoint with correct secret (empty string since not set)
print("Test 3: Alert endpoint (no secret)")
try:
    r = requests.post("http://127.0.0.1:8000/alerts", json={
        "event_id": "test-001",
        "event_type": "login",
        "user": "alice",
        "src_ip": "10.0.1.50",
        "source_system": "azure_ad"
    }, timeout=5)
    print(f"  Status: {r.status_code}")
    print(f"  Body: {r.text[:200]}")
except Exception as e:
    print(f"  Error: {e}")

# Test alert endpoint with wrong secret
print("Test 4: Alert endpoint (wrong secret)")
try:
    r = requests.post("http://127.0.0.1:8000/alerts", 
        json={"event_id": "test-001", "event_type": "login", "user": "alice", "src_ip": "10.0.1.50", "source_system": "azure_ad"},
        headers={"X-Shared-Secret": "wrong"}, timeout=5)
    print(f"  Status: {r.status_code}")
    print(f"  Body: {r.text[:200]}")
except Exception as e:
    print(f"  Error: {e}")

# Keep server running for a bit then exit
import time
time.sleep(3)