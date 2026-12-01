import dal 
from ifaas_client import IfaasClient
from errors import ProjectNotExist, QueryNotExist
from db import CreationStatus

client = IfaasClient()

def refresh_creation_status(project_name,if_name):
    if dal.get_project(project_name) is None :
        raise ProjectNotExist()
    query = dal.get_if(project_name,if_name)
    if query is None:
        raise QueryNotExist()

    if query["transaction_id"] == None:
        return query
    if query["creation_status"] in {"SUCCEEDED", "FAILED"}:
        return query
    
    data = client.get_transaction(query["transaction_id"])
    new_status = CreationStatus(data["status"])
    if new_status == CreationStatus.SUCCEEDED:
        dal.update_creation_status(project_name,if_name,new_status,data["boxId"])
    elif new_status == CreationStatus.FAILED:
        dal.update_creation_status(project_name,if_name,new_status,None)

    return dal.get_if(project_name,if_name)