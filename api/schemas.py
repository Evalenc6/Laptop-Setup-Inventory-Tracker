from pydantic import BaseModel
#This file apparently is used to define what the api accepts from the
#client and what is sends back
#Models
class projectModel(BaseModel):
    id: str
    name: str

class projectAppModel(BaseModel):
    projectID: int
    appName: str
    installCommand: str
    critical: bool
    order: int
    
class deviceModel(BaseModel):
    serialNumber : str
    deviceType : str
    windowsVersion : str
    projectID : int
    lastSeen : str

class deviceStepModel(BaseModel):
    id: int
    serialNumber: str
    appName: str
    status: str
    logPath: str
    timestamp: str
    
#POST /project
#incoming 
class postProject(BaseModel):
    name: str
    #API key assigned to admin to get checked in the backend to allow the project to be created or not
    adminAPIKey: str
#response 
class postProjectRes(BaseModel):
    id: int
    name: str
    #Sends the unhashed key only once and tells the user to save it since 
    #database will only store its hash
    apiKey: str
    
#GET /projects
#incoming: Nothing needs to be sent
#response 
    
class getProjectsRes(BaseModel):
    #List of project  with their names and ids seperated by ID:...Name:... 
    projects : list[projectModel] = []
    
#GET /projects/{id}/devices
#incoming 
class getProjectDevices(BaseModel):
    #Project ID
    id: str

#response 

class getProjectDevicesRes(BaseModel):
    #List of devices from the project id that was requested
    projectDevices: list[deviceModel] = []
    
#Post /devices
#incoming 
class postDevices(BaseModel): 
    device: deviceModel
#response 
class postDevicesRes(BaseModel):
    #If it was added successfully or not
    response: str
    
#GET /devices/{serial}
#incoming 
class getDevicesBySerial(BaseModel):
    serialNum: str
#response 
class getDeviceBySerialRes(BaseModel):
    device: deviceModel
    
#POST /devices/{serial}/steps
#incoming 
class postDeviceSteps(BaseModel):
    #Device Serial Number
    serialNum : str
    appName : str
    status: str
    logPath: str
#response 
class postDeviceStepsRes(BaseModel):
    installStepID: int
    timestamp: str
    
#PATCH /devices/{serial}/steps/{step_id}
#incoming 
class patchStepID(BaseModel):
    serial: str
    stepID: int
    status: str
    logPath: str
#response 
class patchStepIDRes(BaseModel):
    installStepID: int
    timestamp: str

#GET /devices/{serial}/steps
#incoming 
class getDeviceSteps(BaseModel):
    serial: str
#response 
class getDeviceStepsRes(BaseModel):
    steps: list[deviceStepModel] = []

#POST /project/{projectID}/app
#incoming
class postProjectApp(BaseModel):
    projectID: int
    projectApp: projectAppModel
#response
class postProjectAppRes(BaseModel):
    projectAppID: int

#All apps
#GET /projects/{projectID}/apps
#incoming
class getProjectApps(BaseModel):
    projectID: int
#response
class getProjectAppsRes(BaseModel):
    apps: list[projectAppModel] = []
    
#One App
#GET /projects/{projectID}/app/{appName}
#incoming
class getProjectApp(BaseModel):
    projectID: int
    appName: str
#response
class getProjectAppRes(BaseModel):
    app: projectAppModel
    
#PATCH /projects/{projectID}/app/{appName}
#incoming
class patchProjectApp(BaseModel):
    app: projectAppModel
#response
class patchProjectAppRes(BaseModel):
    updatedApp: projectAppModel