# Integration tests for the creation / refresh / execution flow.
# They need the FAKE service running in a separate window:
#     python fake_ifaas.py

import time

import dal
import bl
from ifaas_client import IfaasClient
from errors import (
    IfaasServiceError,
    IfFailed,
    StillPending,
    ProjectNotExist,
    QueryNotExist,
)

WAIT_SECONDS = 4  


def fresh_state():
    dal.clear_projects()
    bl.client = IfaasClient()
    bl.create_project("america", "test project")


def create_ready_query(name="can-enter-bar", expression="age >= 18"):
    """Create a query, wait for the fake service, refresh it, return it."""
    bl.create_if("america", name, {"expression": expression})
    time.sleep(WAIT_SECONDS)
    return bl.refresh("america", name)


def test_create_if_starts_pending():
    fresh_state()
    query = bl.create_if("america", "can-enter-bar", {"expression": "age >= 18"})
    assert query["creation_status"] == "PENDING"
    assert query["transaction_id"].startswith("FA-")
    assert query["box_id"] is None


def test_refresh_stays_pending_at_first():
    fresh_state()
    bl.create_if("america", "can-enter-bar", {"expression": "age >= 18"})
    query = bl.refresh("america", "can-enter-bar")
    assert query["creation_status"] == "PENDING"


def test_refresh_succeeds_with_box_id():
    fresh_state()
    query = create_ready_query()
    assert query["creation_status"] == "SUCCEEDED"
    assert query["box_id"]
    saved = dal.get_if("america", "can-enter-bar")
    assert saved["creation_status"] == "SUCCEEDED"
    assert saved["box_id"] == query["box_id"]


def test_refresh_unsupported_expression_fails():
    fresh_state()
    query = create_ready_query(name="bad-one", expression="foo bar")
    assert query["creation_status"] == "FAILED"
    assert query["box_id"] is None


def test_execution_true_false_and_history():
    fresh_state()
    create_ready_query()
    assert bl.execution("america", "can-enter-bar", {"age": 20}) is True
    assert bl.execution("america", "can-enter-bar", {"age": 13}) is False
    history = dal.get_all_executions("america", "can-enter-bar")
    assert len(history) == 2
    assert history[0]["parameters"] == {"age": 13}   # newest first
    assert history[0]["result"] is False
    assert history[1]["result"] is True


def test_execution_on_pending_raises():
    fresh_state()
    bl.create_if("america", "can-enter-bar", {"expression": "age >= 18"})
    try:
        bl.execution("america", "can-enter-bar", {"age": 20})
        assert False, "should have raised"
    except StillPending:
        pass
    assert dal.get_all_executions("america", "can-enter-bar") == []


def test_execution_on_failed_raises():
    fresh_state()
    create_ready_query(name="bad-one", expression="foo bar")
    try:
        bl.execution("america", "bad-one", {"age": 20})
        assert False, "should have raised"
    except IfFailed:
        pass


def test_execution_missing_project_or_query_raises():
    fresh_state()
    try:
        bl.execution("newyork", "x", {})
        assert False, "should have raised"
    except ProjectNotExist:
        pass
    try:
        bl.execution("america", "does-not-exist", {})
        assert False, "should have raised"
    except QueryNotExist:
        pass


def test_create_if_when_service_down_saves_failed():
    fresh_state()
    bl.client = IfaasClient(base_url="http://127.0.0.1:59999")
    try:
        query = bl.create_if("america", "can-enter-bar", {"expression": "age >= 18"})
    finally:
        bl.client = IfaasClient()
    assert query["creation_status"] == "FAILED"
    assert query["transaction_id"] is None


def test_execution_when_service_down_saves_attempt():
    fresh_state()
    create_ready_query()
    bl.client = IfaasClient(base_url="http://127.0.0.1:59999")
    try:
        bl.execution("america", "can-enter-bar", {"age": 20})
        assert False, "should have raised"
    except IfaasServiceError:
        pass
    finally:
        bl.client = IfaasClient()
    history = dal.get_all_executions("america", "can-enter-bar")
    assert len(history) == 1
    assert history[0]["result"] is None


if __name__ == "__main__":
    tests = [value for name, value in sorted(globals().items())
             if name.startswith("test_") and callable(value)]
    for test in tests:
        test()
        print("passed:", test.__name__)
    print("all passed")