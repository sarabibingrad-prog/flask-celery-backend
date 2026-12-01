# Integration tests for refresh / execution / history through the API.
# The FAKE service must be running in a separate terminal first:
#     python fake_ifaas.py

import time

import dal
from app import app

WAIT_SECONDS = 4  

client = app.test_client()


def fresh_state():
    dal.clear_projects()
    response = client.post("/projects", json={"name": "america", "description": "test"})
    assert response.status_code == 201


def create_query(name="can-enter-bar", expression="age >= 18"):
    response = client.post(
        "/projects/america/ifs",
        json={"name": name, "properties": {"expression": expression}},
    )
    assert response.status_code == 201
    return response.get_json()


def create_ready_query(name="can-enter-bar", expression="age >= 18"):
    create_query(name, expression)
    time.sleep(WAIT_SECONDS)
    response = client.post(f"/projects/america/ifs/{name}/refresh")
    assert response.status_code == 200
    return response.get_json()


def test_create_returns_201_with_pending_status_and_url():
    fresh_state()
    body = create_query()
    assert body["creation_status"] == "PENDING"
    assert "url" in body


def test_refresh_stays_pending_at_first():
    fresh_state()
    create_query()
    response = client.post("/projects/america/ifs/can-enter-bar/refresh")
    assert response.status_code == 200
    assert response.get_json()["creation_status"] == "PENDING"


def test_refresh_succeeds_after_wait():
    fresh_state()
    body = create_ready_query()
    assert body["creation_status"] == "SUCCEEDED"
    assert body["box_id"]


def test_refresh_unsupported_expression_fails():
    fresh_state()
    body = create_ready_query(name="bad-one", expression="foo bar")
    assert body["creation_status"] == "FAILED"


def test_execute_on_pending_returns_409():
    fresh_state()
    create_query()
    response = client.post("/projects/america/ifs/can-enter-bar/executions", json={"age": 20})
    assert response.status_code == 409


def test_execute_on_failed_returns_400():
    fresh_state()
    create_ready_query(name="bad-one", expression="foo bar")
    response = client.post("/projects/america/ifs/bad-one/executions", json={"age": 20})
    assert response.status_code == 400


def test_execute_true_false_and_history():
    fresh_state()
    create_ready_query()

    response = client.post("/projects/america/ifs/can-enter-bar/executions", json={"age": 20})
    assert response.status_code == 200
    assert response.get_json()["result"] is True

    response = client.post("/projects/america/ifs/can-enter-bar/executions", json={"age": 13})
    assert response.status_code == 200
    assert response.get_json()["result"] is False

    response = client.get("/projects/america/ifs/can-enter-bar/executions")
    assert response.status_code == 200
    history = response.get_json()
    assert len(history) == 2
    assert history[0]["parameters"] == {"age": 13}   # newest first
    assert history[1]["parameters"] == {"age": 20}


def test_execute_with_list_body_returns_400():
    fresh_state()
    create_ready_query()
    response = client.post("/projects/america/ifs/can-enter-bar/executions", json=[1])
    assert response.status_code == 400


def test_history_of_missing_query_returns_404():
    fresh_state()
    response = client.get("/projects/america/ifs/nope/executions")
    assert response.status_code == 404


def test_refresh_of_missing_project_returns_404():
    fresh_state()
    response = client.post("/projects/nowhere/ifs/x/refresh")
    assert response.status_code == 404


if __name__ == "__main__":
    tests = [value for name, value in sorted(globals().items())
             if name.startswith("test_") and callable(value)]
    for test in tests:
        test()
        print("passed:", test.__name__)
    print("all passed")