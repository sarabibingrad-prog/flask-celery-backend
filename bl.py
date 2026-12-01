import dal
import uuid
import logging
from errors import ProjectAlreadyExists , ProjectNotExist, ProjectNotEmpty, QueryAlreadyExists , QueryNotExist , IfaasServiceError, IfFailed , StillPending 
from ifaas_client import IfaasClient
from db import CreationStatus
from refresh_def import client, refresh_creation_status
import tasks


logger = logging.getLogger(__name__)

def create_project(name , description):
    if dal.get_project(name) is not None:
        raise ProjectAlreadyExists()
    dal.create_project(name,description)


def edit_project(name,new_name : str | None = None, description :str | None = None):
    if dal.get_project(name) is None :
        raise ProjectNotExist()
    if new_name:
        if new_name != name and dal.get_project(new_name) is not None:
            raise ProjectAlreadyExists()
        if new_name != name:
            dal.edit_project_name(name,new_name)
            name = new_name

    if description is not None:
        dal.edit_project(name,description)
        
    return dal.get_project(name)
   


def get_project(name):
    project = dal.get_project(name)
    if project is None:
        raise ProjectNotExist()
    return project

def get_all_projects():
    return dal.get_all_projects()

def delete_project(name):
    project = dal.get_project(name)
    if project is None :
        raise ProjectNotExist()
    if project["ifs"] :
        raise ProjectNotEmpty()
    dal.delete_project(name)

def create_if(project_name,if_name,properties):
    if dal.get_project(project_name) is None :
        raise ProjectNotExist()
    if dal.get_if(project_name,if_name) is not None:
        raise QueryAlreadyExists()
    if_id = str(uuid.uuid4())
    try:
        transaction_id = client.create_if(if_name,properties)
        status = CreationStatus.PENDING
    except IfaasServiceError :
        transaction_id = None
        status = CreationStatus.FAILED

    dal.add_if(project_name,if_id,if_name,properties,status,transaction_id)
    if status == CreationStatus.PENDING:
        try:
            tasks.check_creation_status.delay(project_name,if_name)
        except Exception:
            logger.info("failed to send task for %s/%s ", project_name, if_name)
            dal.update_creation_status(project_name, if_name, CreationStatus.FAILED, None)
    return dal.get_if(project_name,if_name)


def delete_if(project_name , if_name):
    if dal.get_project(project_name) is None :
        raise ProjectNotExist()
    if dal.get_if(project_name,if_name) is None:
        raise QueryNotExist()
    dal.delete_if(project_name , if_name)


def refresh(project_name,if_name):
   return refresh_creation_status(project_name,if_name)

def execution(project_name,if_name,parameters):
    if dal.get_project(project_name) is None :
        raise ProjectNotExist()
    query = dal.get_if(project_name,if_name)
    if query is None:
        raise QueryNotExist()
    if query["creation_status"] == "FAILED":
        raise IfFailed()
    if query["creation_status"] == "PENDING":
        raise StillPending()
    try:
        result = client.execute_if(parameters,query["box_id"])
    except IfaasServiceError:
        dal.save_execution(project_name,if_name,parameters,None)
        raise
    
    dal.save_execution(project_name,if_name,parameters,result)
    return result


def get_executions(project_name,if_name):
    if dal.get_project(project_name) is None :
        raise ProjectNotExist()
    if dal.get_if(project_name,if_name) is None:
        raise QueryNotExist()
    return dal.get_all_executions(project_name,if_name)

    
    print("all passed")

    