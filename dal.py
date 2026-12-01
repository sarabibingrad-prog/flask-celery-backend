from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from db import engine, Project, Query ,Execution


def _query_to_dict(query):
    return{
        "id" : query.id,
        "name":query.query_name,
        "properties":query.properties,
        "transaction_id":query.transaction_id,
        "box_id":query.box_id,
        "creation_status":query.creation_status.value
    }

def _project_to_dict(project):
    return{
        "name": project.name , 
        "description": project.description,
        "ifs": {q.query_name :_query_to_dict(q) for q in project.ifs}
    }

def _execution_to_dict(execution):
    return{
        "id":execution.id,
        "date":execution.date.isoformat(),
        "parameters":execution.parameters,
        "result" :execution.result
    }

def clear_projects():
    with Session(engine) as session:
        session.execute(delete(Execution))
        session.execute(delete(Query))
        session.execute(delete(Project))
        session.commit()

def create_project(name,description):
    with Session(engine) as session:
        session.add(Project(name = name,description = description))
        session.commit()

def get_project(name):
    with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == name)).first()
        if project is None:
            return None
        return _project_to_dict(project)

def get_all_projects ():
   with Session(engine) as session:
        projects = session.scalars(select(Project)).all()
        return {p.name: _project_to_dict(p) for p in projects}

def get_all_executions(project_name,if_name):
    with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == project_name)).first()
        query = session.scalars(select(Query).where(Query.project == project, Query.query_name ==if_name)).first()
        execution = session.scalars(select(Execution).where(Execution.query == query).order_by(Execution.date.desc(),Execution.id.desc())).all()
        return [_execution_to_dict(e) for e in execution]


def delete_project(name):
    with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == name)).first()
        if project is not None:
            session.delete(project)
            session.commit()
    

def edit_project(name,description):
    with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == name)).first()  
        project.description = description
        session.commit()

def edit_project_name(name, new_name):
    with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == name)).first()
        project.name =new_name
        session.commit()

def add_if(project_name,if_id ,if_name, properties,status , transaction_id : str | None = None ):
    with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == project_name)).first()
        session.add(Query(id = if_id, query_name = if_name, properties = properties,project =project,creation_status = status,transaction_id =transaction_id))
        session.commit()

def delete_if(project_name,if_name):
    with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == project_name)).first()
        query = session.scalars(select(Query).where(Query.project == project, Query.query_name ==if_name)).first()
        if query is not None:
            session.delete(query)
            session.commit()

def get_if(project_name,if_name):
   with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == project_name)).first()
        query = session.scalars(select(Query).where(Query.project == project, Query.query_name ==if_name)).first()
        if query is None:
            return None
        return _query_to_dict(query)


def update_creation_status(project_name,if_name,status, box_id):
    with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == project_name)).first()
        query = session.scalars(select(Query).where(Query.project == project, Query.query_name ==if_name)).first()
        if query is None:
            return None
        query.box_id = box_id
        query.creation_status = status
        session.commit()

def save_execution(project_name,if_name,parameters,result):
    with Session(engine) as session:
        project = session.scalars(select(Project).where(Project.name == project_name)).first()
        query = session.scalars(select(Query).where(Query.project == project, Query.query_name ==if_name)).first()
        session.add(Execution(query =query ,parameters = parameters, result = result))
        session.commit()