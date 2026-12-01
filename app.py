import bl
import logging
from flask import Flask, jsonify, request , url_for
from marshmallow import Schema, fields, validate, ValidationError as MarshmallowValidationError, validates_schema
from pydantic import BaseModel, ValidationError as PydanticValidationError , Field , ConfigDict , model_validator
from errors import AppError , WrongJsonFormat

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

@app.errorhandler(AppError)
def handle_app_error(err):
    return jsonify({"error": err.message}), err.status_code

@app.errorhandler(MarshmallowValidationError)
def handle_marshmallow_error(err):
    return jsonify({"error": err.messages}), 400

@app.errorhandler(PydanticValidationError)
def handle_pydantic_error(err):
     return jsonify({"error": err.errors(include_url=False , include_context=False)}), 400


class IfRequest(BaseModel):
   model_config = ConfigDict(extra="forbid")
   name : str = Field(pattern=r"^[a-z-]+$")
   properties: dict[str, str]

   @model_validator(mode="after")
   def validate_properties(self):
       if "expression" not in self.properties:
           raise ValueError("properties must contain 'expression'")
       return self

class ProjectSchema(Schema):
    name = fields.Str(
      required=True,
      validate=validate.Regexp("^[a-z0-9-]+$", error="Name contain wrong characters"))
    description = fields.Str(allow_none=True)

class ProjectUpdateSchema(Schema):
    name = fields.Str(
        validate=validate.Regexp("^[a-z0-9-]+$", error="Name contain wrong characters"))
    description = fields.Str(allow_none=True)
        
    @validates_schema
    def validate_not_empty(self, data, **kwargs):
        if not data:
            raise MarshmallowValidationError("At least one field (name or description) must be provided")



project_schema = ProjectSchema()
project_update_schema = ProjectUpdateSchema()

def check_json_format():
    data = request.get_json(force=True,silent=True)
    if data is None:
        raise WrongJsonFormat()
    return data

@app.route("/projects", methods=["POST"])
def create_project ():
    json_data = check_json_format()
    validated_data = project_schema.load(json_data)
    bl.create_project(validated_data["name"], validated_data.get("description"))
    return jsonify({"message" : "The project was added successfully."}),201

@app.route("/projects", methods=["GET"])
def get_all_projects ():
    projects = bl.get_all_projects()
    return jsonify(projects),200

@app.route("/projects/<string:key>", methods=["GET"])
def get_project_by_name(key):
    project = bl.get_project(key)
    return jsonify(project), 200

@app.route("/projects/<string:key>", methods=["PUT"])
def update_project (key) :
    json_data = check_json_format()
    validated_data = project_update_schema.load(json_data)
    updated_project = bl.edit_project(key,validated_data.get("name"),validated_data.get("description"))
    return  jsonify({"message": "Project updated", "project": {updated_project["name"]: updated_project}}), 200 
    

@app.route("/projects/<string:key>", methods=["DELETE"])
def delete_project(key):
    bl.delete_project(key)
    return "",204
   

@app.route("/projects/<string:key>/ifs", methods=["POST"])
def create_if(key):
    json_data = check_json_format()
    validated_data = IfRequest.model_validate(json_data)
    query = bl.create_if(key,validated_data.name,validated_data.properties)

   
    response_data = {
        "id": query["id"],
        "name": query["name"],
        "properties": query["properties"],
        "creation_status": query["creation_status"],
    }

    if query["creation_status"] != "FAILED":
        response_data["url"] = url_for("delete_if", key=key, if_name=query["name"], _external=True)
    
    return jsonify(response_data), 201

@app.route("/projects/<string:key>/ifs/<string:if_name>", methods=["DELETE"])
def delete_if(key,if_name):
    bl.delete_if(key,if_name)
    return "" , 204

@app.route("/projects/<string:key>/ifs/<string:if_name>/refresh", methods=["POST"])
def check_status(key,if_name):
    result = bl.refresh(key,if_name)
    return jsonify(result),200

@app.route("/projects/<string:key>/ifs/<string:if_name>/executions",methods=["POST"])
def execution(key,if_name):
    json_data = check_json_format()
    if not isinstance(json_data, dict):
        raise WrongJsonFormat()
    result = bl.execution(key,if_name,json_data)
    return jsonify({"message":"Query was executed","result":result}),200

@app.route("/projects/<string:key>/ifs/<string:if_name>/executions", methods=["GET"])
def get_all_execution(key,if_name):
    result = bl.get_executions(key,if_name)
    return jsonify(result),200
     
         
if __name__ == "__main__":		
    app.run()

