# API tests for projects and queries (creation, edit, delete).
# These tests do NOT need the fake service: if it is not running,
# queries are saved with status FAILED, and the API still answers 201.

import dal
from app import app

client = app.test_client()
dal.clear_projects()

EXPR = {"expression": "age >= 18"}

response = client.post("/projects", json={"name": "america", "description": "my first project"})
assert response.status_code == 201
response = client.get("/projects/america")
assert response.status_code == 200
assert response.get_json()["description"] == "my first project"
response = client.post("/projects", json={"name": "america", "description": "my first project"})
assert response.status_code == 409
response = client.post("/projects", json={"name": "newyork", "description": "my project"})
assert response.status_code == 201
response = client.post("/projects", json={"name": "aMerica", "description": "my first project"})
assert response.status_code == 400
response = client.post("/projects", json=[1, 3])
assert response.status_code == 400
response = client.put("/projects/bulgaria", json={"description": "my second project"})
assert response.status_code == 404

# create a query: now 201, with a status in the answer
response = client.post("/projects/america/ifs", json={"name": "nklr", "properties": EXPR})
assert response.status_code == 201
assert response.get_json()["creation_status"] in ("PENDING", "FAILED")

# rename and edit
response = client.put("/projects/america", json={"name": "amer", "description": "my first project"})
assert response.status_code == 200
response = client.put("/projects/amer", json={"description": "my second project"})
assert response.status_code == 200
response = client.get("/projects/amer")
assert response.get_json()["description"] == "my second project"
assert "nklr" in response.get_json()["ifs"]          # the query moved with the project
response = client.put("/projects/amer", json={"name": "newyork"})
assert response.status_code == 409
response = client.put("/projects/amer", json={})
assert response.status_code == 400

# queries: errors
response = client.post("/projects/america/ifs", json={"name": "jhjh", "properties": EXPR})
assert response.status_code == 404                    # "america" was renamed
response = client.post("/projects/amer/ifs", json={"name": "jh?jh", "properties": EXPR})
assert response.status_code == 400
response = client.post("/projects/amer/ifs", json={"name": "nklr", "properties": EXPR})
assert response.status_code == 409                    # same name, same project
response = client.post("/projects/amer/ifs", json={"name": "nodefn", "properties": {"ghv": "x"}})
assert response.status_code == 400                    # properties without 'expression'
response = client.post("/projects/amer/ifs", json=[1])
assert response.status_code == 400

# queries: success
response = client.post("/projects/amer/ifs", json={"name": "jhjh", "properties": EXPR})
assert response.status_code == 201
response = client.post("/projects/newyork/ifs", json={"name": "hrse", "properties": EXPR, "extra": "1"})
assert response.status_code == 400                    # extra field is forbidden
response = client.post("/projects/newyork/ifs", json={"name": "jhjh", "properties": EXPR})
assert response.status_code == 201                    # same query name in another project
response = client.get("/projects/newyork")
assert response.status_code == 200


response = client.delete("/projects/amer")
assert response.status_code == 409                    # project is not empty
response = client.delete("/projects/amer/ifs/jhjh")
assert response.status_code == 204
response = client.get("/projects")
assert response.status_code == 200
assert "amer" in response.get_json() and "newyork" in response.get_json()
response = client.delete("/projects/amer/ifs/jh")
assert response.status_code == 404
response = client.delete("/projects/amer/ifs/nklr")
assert response.status_code == 204
response = client.delete("/projects/amer")
assert response.status_code == 204
response = client.delete("/projects/amer/ifs/jhjh")
assert response.status_code == 404                    # the project no longer exists

print("all passed")
