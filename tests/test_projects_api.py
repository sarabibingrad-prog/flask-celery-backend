
def test_tc14_create_project_duplicate_name_returns_409(client):
    response = client.post("/projects", json={"name": "america", "description": "my first project"})
    assert response.status_code == 201
    response = client.post("/projects", json={"name": "america", "description": "my first project"})
    assert response.status_code == 409