# manual_check.py
#
# End-to-end check through the real API:
#   client -> API -> BL -> Celery task -> fake service -> back.
#
# Before running, these must be up (each in its own terminal):
#   1. Redis (inside Ubuntu)         redis-server --daemonize yes
#   2. python fake_ifaas.py          (port 5001)
#   3. python -m celery -A tasks worker --loglevel=info --pool=solo
#   4. python app.py                 (port 5000)

import time

import requests

BASE = "http://127.0.0.1:5000"

# 1. create a project and a query
requests.delete(f"{BASE}/projects/demo/ifs/can-enter-bar")   # clean leftovers, ignore the answer
requests.delete(f"{BASE}/projects/demo")
r = requests.post(f"{BASE}/projects", json={"name": "demo", "description": "manual check"})
print("create project:", r.status_code)

r = requests.post(
    f"{BASE}/projects/demo/ifs",
    json={"name": "can-enter-bar", "properties": {"expression": "age >= 18"}},
)
print("create query:", r.status_code, r.json()["creation_status"])


for second in range(0, 60, 3):
    r = requests.get(f"{BASE}/projects/demo")
    status = r.json()["ifs"]["can-enter-bar"]["creation_status"]
    print(f"after {second} seconds: {status}")
    if status != "PENDING":
        break
    time.sleep(3)


r = requests.post(f"{BASE}/projects/demo/ifs/can-enter-bar/executions", json={"age": 20})
print("execute age=20:", r.status_code, r.json())

r = requests.post(f"{BASE}/projects/demo/ifs/can-enter-bar/executions", json={"age": 13})
print("execute age=13:", r.status_code, r.json())


r = requests.get(f"{BASE}/projects/demo/ifs/can-enter-bar/executions")
print("history:", r.status_code)
for execution in r.json():
    print("  ", execution["parameters"], execution["result"])