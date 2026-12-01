import dal
import bl
from errors import ProjectAlreadyExists , ProjectNotExist, ProjectNotEmpty, QueryAlreadyExists , QueryNotExist


dal.clear_projects()


bl.create_project("america","first")
assert bl.get_project("america")["description"] == "first"
bl.create_project("bulgaria","second")
assert bl.get_project("bulgaria")["description"] == "second"

try:
    bl.create_project("america","first")
    assert False, "should have raised"
except ProjectAlreadyExists:
    pass


try:
    bl.edit_project("newyork","newyork","second")
    assert False, "should have raised"
except ProjectNotExist :
    pass


try:
    bl.edit_project("america","bulgaria","second")
    assert False, "should have raised"
except ProjectAlreadyExists:
    pass
assert bl.get_project("america")["description"] == "first"

bl.edit_project("bulgaria",description="three")
assert bl.get_project("bulgaria")["description"] == "three"

try:
    bl.get_project("newyork")
    assert False, "should have raised"
except ProjectNotExist:
    pass


try:
    bl.create_if("newyork", "ifone",{"expression" :"hvfdj"})
    assert False, "should have raised"
except ProjectNotExist:
    pass


bl.create_if("america", "ifone",{"expression" :"hvfdj"})
print(dal.get_if("america", "ifone")["creation_status"])
assert "america" in bl.get_all_projects()
assert "ifone" in bl.get_project("america")["ifs"]

try:
    bl.create_if("america", "ifone",{"expression" :"hvfdj"})
    assert False, "should have raised"
except QueryAlreadyExists:
    pass

try:
    bl.delete_if("newyork","ifone")
    assert False, "should have raised"
except ProjectNotExist:
    pass

try:
    bl.delete_if("bulgaria","iftwo")
    assert False, "should have raised"
except QueryNotExist:
    pass

try:
    bl.delete_project("america")
    assert False, "should have raised"
except ProjectNotEmpty:
    pass

try:
    bl.delete_project("newyork")
    assert False, "should have raised"
except ProjectNotExist:
    pass



bl.delete_if("america","ifone")

bl.delete_project("america")

try:
    bl.get_project("america")
    assert False, "should have raised"
except ProjectNotExist:
    pass

print("all passed")
