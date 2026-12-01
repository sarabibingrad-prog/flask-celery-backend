import pytest
import tasks
import refresh_def
import logging
import dal
from celery.exceptions import Retry
from errors import IfaasServiceError
from celery.exceptions import MaxRetriesExceededError


def test_tc24_transaction_still_pending(monkeypatch):
    monkeypatch.setattr(refresh_def, "refresh_creation_status",lambda project,if_name : {"creation_status":"PENDING"})

    with pytest.raises(Retry):
        tasks.check_creation_status("project", "query")

def test_tc19_succeeded_does_not_retry(monkeypatch):
    monkeypatch.setattr(refresh_def, "refresh_creation_status",lambda project,if_name : {"creation_status":"SUCCEEDED"})
    result = tasks.check_creation_status("project", "query")
    assert result is None

def test_tc22_service_failure(monkeypatch,caplog):
    def fake_refresh(project, if_name):
        raise IfaasServiceError("service unavailable")
    monkeypatch.setattr(refresh_def, "refresh_creation_status", fake_refresh)


    with caplog.at_level(logging.INFO):
        with pytest.raises(Retry):
            tasks.check_creation_status("project", "query")
    assert "will retry" in caplog.text

def test_tc26_send_delay_to_celery_when_pending(client,monkeypatch):

    monkeypatch.setattr(refresh_def.client, "create_if", lambda if_name, properties: "tx-1")
    calls = []
    monkeypatch.setattr(tasks.check_creation_status, "delay", lambda *a, **k: calls.append(a))
    
    client.post("/projects", json={"name": "america", "description": "x"})
    response = client.post("/projects/america/ifs", json={"name": "queary", "properties": {"expression": "age >= 18"}})

    assert response.status_code == 201
    assert len(calls) == 1
    assert response.status_code == 201
    assert calls == [("america", "queary")]

def test_tc27_when_failed_dont_send_to_celery(client,monkeypatch):
    def fake_create(project, if_name):
        raise IfaasServiceError("service unavailable")
    
    monkeypatch.setattr(refresh_def.client, "create_if",fake_create)
    calls = []
    monkeypatch.setattr(tasks.check_creation_status, "delay", lambda *a, **k: calls.append(a))

    client.post("/projects", json={"name": "america", "description": "x"})
    response = client.post("/projects/america/ifs", json={"name": "queary", "properties": {"expression": "age >= 18"}})

    assert response.get_json()["creation_status"] == "FAILED"
    assert calls == []

def test_tc23_all_tries_end(caplog,monkeypatch,client):

    def fake_retry(*args, **kwargs):
        raise MaxRetriesExceededError("arrive max retries")

    monkeypatch.setattr(refresh_def.client, "create_if", lambda if_name, properties: "tx-1")
    calls = []
    monkeypatch.setattr(tasks.check_creation_status, "delay", lambda *a, **k: calls.append(a))
    monkeypatch.setattr(refresh_def, "refresh_creation_status",lambda project,if_name : {"creation_status":"PENDING"})
    monkeypatch.setattr(tasks.check_creation_status, "retry", fake_retry)

    client.post("/projects", json={"name": "america", "description": "x"})
    response = client.post("/projects/america/ifs", json={"name": "query", "properties": {"expression": "age >= 18"}})
    assert response.status_code == 201

    with caplog.at_level(logging.INFO):
        tasks.check_creation_status("america", "query")
    assert "giving up" in caplog.text
    query = dal.get_if("america", "query")
    assert query["creation_status"] == "FAILED"