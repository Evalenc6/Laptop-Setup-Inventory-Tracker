from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr
#This file apparently is used to define what the api accepts from the
#client and what is sends back
#Models
class ProjectModel(BaseModel):
    #model config line allows fastapi to turn database rows into JSON to allow project.id in main.py
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str

class ProjectAppModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    app_name: str
    install_command: str
    critical: bool
    install_order: int

class PatchProjectApp(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    app_name: str | None = None
    install_command: str | None = None
    critical: bool | None = None
    install_order: int | None = None

class DeviceCreate(BaseModel):
    serial_number : str
    model : str
    windows_version : str
    windows_edition: str
    
class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    serial_number : str
    model : str
    windows_version : str
    windows_edition: str
    project_id : int
    last_seen : str

class DeviceStepModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    serial_number: str
    app_name: str
    status: Literal["pending","running","succeeded","failed"]
    log_path: str | None = None
    timestamp: str
    
class AdminCreate(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    password: str
    
    
class AdminPatch(BaseModel):
    first_name: str | None = None
    last_name: str | None = None

class AdminPatchPassword(BaseModel):
    updatedPassword: str
    oldPassword: str
    email: str
    
class AdminPatchPasswordOut(BaseModel):
    jwt: str
    raw_refresh: str

class RefreshToken(BaseModel):
    email: str
    refresh: str

class RefreshTokenOut(BaseModel):
    jwt: str
    
class Login(BaseModel):
    email: str
    password: str
    
class LoginOut(BaseModel):
    jwt: str
    raw_refresh: str
    
class Logout(BaseModel):
    email: str
    raw_refresh: str
    
#POST /project
#incoming 
class PostProject(BaseModel):
    name: str
#response 
class PostProjectRes(BaseModel):
    id: int
    name: str
    #Sends the unhashed key only once and tells the user to save it since 
    #database will only store its hash
    api_key: str
    
    
#GET /projects/{id}/devices
#response 
class GetProjectDevicesRes(BaseModel):
    #List of devices from the project id that was requested
    projectDevices: list[DeviceOut] = []
    
#Post /devices
#response 
class PostDevicesRes(BaseModel):
    #If it was added successfully return a install list
    install_list: list[ProjectAppModel] = []
    
    
#POST /devices/{serial}/steps
#incoming 
class PostDeviceSteps(BaseModel):
    #Device Serial Number
    app_name : str
    status: Literal["pending","running","succeeded","failed"]
    log_path: str | None = None
#response 
class PostDeviceStepsRes(BaseModel):
    install_step_id: int
    timestamp: str
    
#PATCH /devices/{serial}/steps/{step_id}
#incoming serial and step id are function parameters and dont need to be in the schema
class PatchStepID(BaseModel):
    status: Literal["pending","running","succeeded","failed"]
    log_path: str | None = None
#response 
class PatchStepIDRes(BaseModel):
    install_step_id: int
    timestamp: str

#GET /devices/{serial}/steps
#response 
class GetDeviceStepsRes(BaseModel):
    steps: list[DeviceStepModel] = []

#POST /project/{projectID}/app
#response
class PostProjectAppRes(BaseModel):
    project_app_id: int

#All apps
#GET /projects/{projectID}/apps
#response
class GetProjectAppsRes(BaseModel):
    apps: list[ProjectAppModel] = []
    
#One App
#GET /projects/{projectID}/app/{appName}
#response
class GetProjectAppRes(BaseModel):
    app: ProjectAppModel
    
#PATCH /projects/{projectID}/app/{appName}
#response
class PatchProjectAppRes(BaseModel):
    updated_app: ProjectAppModel
    
#POST | /admin | creates an admin with the credentials of another admin user

#post

#response