# Integration tests: they talk to the FAKE service, so start it first,
# in a separate window:   python fake_ifaas.py
# Then run this file:     python test_ifaas_client.py

import time

from ifaas_client import IfaasClient
from errors import IfaasServiceError, TransactionError, IfError

client = IfaasClient()  


def create_and_wait(expression):
    """Create an IF, wait until the transaction finishes, return the transaction."""
    transaction_id = client.create_if("test-if", {"expression": expression})
    time.sleep(4)  # the fake service takes about 3 seconds
    return transaction_id, client.get_transaction(transaction_id)


def test_create_returns_transaction_id():
    transaction_id = client.create_if("test-if", {"expression": "age >= 18"})
    assert transaction_id.startswith("FA-")


def test_transaction_is_pending_at_first():
    transaction_id = client.create_if("test-if", {"expression": "age >= 18"})
    transaction = client.get_transaction(transaction_id)
    assert transaction["status"] == "PENDING"
    assert "boxId" not in transaction


def test_transaction_succeeds_with_box_id():
    _, transaction = create_and_wait("age >= 18")
    assert transaction["status"] == "SUCCEEDED"
    assert transaction["boxId"]


def test_execute_true_and_false():
    _, transaction = create_and_wait("age >= 18")
    box_id = transaction["boxId"]
    assert client.execute_if({"age": 20}, box_id) is True
    assert client.execute_if({"age": 13}, box_id) is False


def test_unsupported_expression_fails():
    _, transaction = create_and_wait("foo bar")
    assert transaction["status"] == "FAILED"
    assert "boxId" not in transaction


def test_unknown_transaction_raises():
    try:
        client.get_transaction("FA-does-not-exist")
        assert False, "should have raised"
    except TransactionError as err:
        assert err.message == "Transaction not found"


def test_unknown_box_id_raises():
    try:
        client.execute_if({"age": 20}, "does-not-exist")
        assert False, "should have raised"
    except IfError as err:
        assert err.message == "If not found"


def test_service_unavailable_raises():
    dead_client = IfaasClient(base_url="http://127.0.0.1:59999")
    try:
        dead_client.create_if("test-if", {"expression": "age >= 18"})
        assert False, "should have raised"
    except IfaasServiceError as err:
        assert err.status_code == 502


if __name__ == "__main__":
    tests = [value for name, value in sorted(globals().items())
             if name.startswith("test_") and callable(value)]
    for test in tests:
        test()
        print("passed:", test.__name__)
    print("all passed")