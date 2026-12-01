
import dal
from db import CreationStatus

PROPS = {"expression": "age >= 18"}

dal.clear_projects()

# --- projects ---
dal.create_project("bulgaria", "getyd")
project = dal.get_project("bulgaria")
assert project is not None
assert project["name"] == "bulgaria"
assert project["description"] == "getyd"
assert project["ifs"] == {}

# --- add a query that was sent to the service (PENDING, with a transaction id) ---
dal.add_if("bulgaria", "gftdgfcbk", "enter-bar", PROPS, CreationStatus.PENDING, "FA-123")

query = dal.get_if("bulgaria", "enter-bar")
assert query["id"] == "gftdgfcbk"
assert query["name"] == "enter-bar"
assert query["properties"] == PROPS
assert query["transaction_id"] == "FA-123"
assert query["box_id"] is None
assert query["creation_status"] == "PENDING"

assert dal.get_if("bulgaria", "does-not-exist") is None

# --- add a query that could not be sent (FAILED, no transaction id) ---
dal.add_if("bulgaria", "abc", "failed-one", PROPS, CreationStatus.FAILED)

failed = dal.get_if("bulgaria", "failed-one")
assert failed["transaction_id"] is None
assert failed["creation_status"] == "FAILED"

# --- update the creation status ---
dal.update_creation_status("bulgaria", "enter-bar", CreationStatus.SUCCEEDED, "box-1")

updated = dal.get_if("bulgaria", "enter-bar")
assert updated["creation_status"] == "SUCCEEDED"
assert updated["box_id"] == "box-1"

print(dal.get_all_executions("bulgaria", "enter-bar"))

# --- executions ---
assert dal.get_all_executions("bulgaria", "enter-bar") == []

dal.save_execution("bulgaria", "enter-bar", {"age": 20}, True)
dal.save_execution("bulgaria", "enter-bar", {"age": 13}, False)
dal.save_execution("bulgaria", "enter-bar", {"age": 99}, None)   # an attempt that failed

history = dal.get_all_executions("bulgaria", "enter-bar")
assert len(history) == 3
assert history[0]["parameters"] == {"age": 99}    # newest first
assert history[0]["result"] is None
assert history[1]["result"] is False
assert history[2]["result"] is True

# --- editing a project does not touch its queries ---
dal.edit_project("bulgaria", "new_one")
assert dal.get_project("bulgaria")["description"] == "new_one"
assert dal.get_if("bulgaria", "enter-bar") is not None

# --- renaming a project: the queries move with it ---
dal.edit_project_name("bulgaria", "newyork")

assert dal.get_project("bulgaria") is None
assert dal.get_project("newyork") is not None
assert dal.get_project("newyork")["name"] == "newyork"
assert dal.get_if("newyork", "enter-bar") is not None
assert "newyork" in dal.get_all_projects()
assert len(dal.get_all_executions("newyork", "enter-bar")) == 3   # history moved too


dal.delete_if("newyork", "enter-bar")
assert dal.get_if("newyork", "enter-bar") is None
assert dal.get_if("newyork", "failed-one") is not None
assert dal.get_project("newyork") is not None

dal.delete_if("newyork", "failed-one")
dal.delete_project("newyork")
assert dal.get_project("newyork") is None

print("all passed")