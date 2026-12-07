#API and SQLite imports
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session
from database import engine, get_db
from typing import Annotated
import models, schemas
from pathlib import Path
from datetime import datetime, timezone, timedelta

#hashing imports
import hmac, hashlib, secrets, os
from dotenv import load_dotenv
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

#JWT authentication
import jwt

#Pepper
load_dotenv(Path(__file__).parent / "api.env")
SERVER_PEPPER = os.getenv("API_KEY_PEPPER")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not SERVER_PEPPER:
    raise RuntimeError("API_KEY_PEPPER missing")
elif not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY missing")

#models created in SQLite
models.Base.metadata.create_all(bind=engine)

#API Key Headers
admin_api_key_header = APIKeyHeader(name ="Admin-API-Key")
project_api_key_header = APIKeyHeader(name="Project-API-Key")
refresh_token_header = APIKeyHeader(name="Refresh-Token")

#password hasher
ph = PasswordHasher()

def gen_key() -> str:
    apiKey= secrets.token_urlsafe(32)
    return apiKey

#Generate API Key with a pepper
def hash_api_key(rawAPIKey: str) -> str:
    
    return hmac.new(
        key=SERVER_PEPPER.encode(),
        msg=rawAPIKey.encode("utf-8"),
        digestmod=hashlib.sha256
    ).hexdigest()

#Generate Refresh Token with pepper
def hash_refresh_token(rawRefresh: str) ->str:
    return hmac.new(
        key=JWT_SECRET_KEY.encode(),
        msg=rawRefresh.encode("utf-8"),
        digestmod=hashlib.sha256
    ).hexdigest()


#Changing this to JWT check is better since its everywhere in script
def verify_admin_jwt(sent_jwt: Annotated[str, Depends(admin_api_key_header)]):
    #jwt.decode will check if its expired or invalid signature 
    try:
        decodedJWT = jwt.decode(sent_jwt, JWT_SECRET_KEY, algorithms=["HS256"])
        return decodedJWT.get("sub")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid Token")
     
def verify_project_key(apiKey: Annotated[str, Depends(project_api_key_header)], db:Session = Depends(get_db)) -> int:
    hashAPIKey = hash_api_key(apiKey)
    project = db.query(models.Project).filter(hashAPIKey == models.Project.api_key_hash).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key"
        )
        
    return project.id

    
#Creating admin JWT, we will send in sub, expiration will be 60 minutes after
#Sub will be firstnamelastname_email for now role will always be admin
def genAdminJWT(userID: str, role:str = "admin") -> str:
    now = datetime.now(timezone.utc)
    payload ={
        "sub": userID,
        "role": role,
        "iat": now,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=60)
    }
    
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm="HS256")
    return token

#Generate admin password hash use a slow password hash like Argon2  
def hash_admin_passwd(password: str) -> str:
    password_hash = ph.hash(password)
    return password_hash

#Starting api
app = FastAPI()

#POST | /project
@app.post("/projects", response_model=schemas.PostProjectRes, status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_admin_jwt)])
def createProject(project: schemas.PostProject, db: Session = Depends(get_db)):
    existing = db.query(models.Project).filter(project.name == models.Project.name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Project already exists")
    
    apiKey = gen_key()
    db_project = models.Project(
        #Assuming that the id will increment itself i didn't put it here
        name = project.name,
        api_key_hash = hash_api_key(apiKey)
    )
    
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    #Let the user know that they have to save it
    return {"id":db_project.id, "name": db_project.name, "api_key": apiKey}

#GET | /projects
@app.get("/projects", response_model=list[schemas.ProjectModel], dependencies=[Depends(verify_admin_jwt)])
def getProjects(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    #Since the response model is project model it only sends id and name back
    return db.query(models.Project).offset(skip).limit(limit).all()

#GET | /projects/{project_id}/devices
@app.get("/projects/{project_id}/devices", response_model=list[schemas.DeviceOut], dependencies=[Depends(verify_admin_jwt)])
def getProjectDevices(project_id: int, skip: int=0, limit: int=100, db:Session=Depends(get_db)):
    return (db.query(models.Device)
            .filter(project_id==models.Device.project_id)
            .offset(skip).limit(limit).all())

#POST | /devices 
@app.post("/devices", response_model=list[schemas.ProjectAppModel])
def postDevices(device: schemas.DeviceCreate, db: Session=Depends(get_db), project_id: int = Depends(verify_project_key)):
    existingDevice = db.query(models.Device).filter(device.serial_number == models.Device.serial_number).first()
    now = datetime.now(timezone.utc).isoformat()
    if existingDevice:
        #If it exists in the project already just send it the install script but 
        #update windows version and edition 
        for key, value in device.model_dump().items():
            setattr(existingDevice, key, value)
        existingDevice.project_id = project_id
        existingDevice.last_seen = now
    else:
        db.add(models.Device(**device.model_dump(), project_id=project_id, last_seen=now))
    #Add the device to the project
    
    db.commit()
    #In the end we return the install list 
    return (db.query(models.Project_App)
            .filter(project_id == models.Project_App.project_id)
            .order_by(models.Project_App.install_order)
            .all()) 
    
#GET | /devices/{serial_number}
@app.get("/devices/{serial_number}", response_model=schemas.DeviceOut, dependencies=[Depends(verify_admin_jwt)])
def getDevicesBySerial(serial_number: str, db:Session=Depends(get_db)):
    #Get the device from the device table
    device= db.query(models.Device).filter(serial_number == models.Device.serial_number).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    return device

#POST | /devices/{serial_number}/step
@app.post("/devices/{serial_number}/step", response_model=schemas.PostDeviceStepsRes)
def postDevicesSteps(deviceStep: schemas.PostDeviceSteps, serial_number: str, db:Session=Depends(get_db), project_id: int=Depends(verify_project_key)):
    #Find the device serial number and check if it is part of that project still
    device = db.query(models.Device).filter(models.Device.serial_number == serial_number).first()
    if not device or device.project_id != project_id:
        raise HTTPException(status_code=404, detail="Device not found")
    
    now = datetime.now(timezone.utc).isoformat()
    #update that the device last seen
    device.last_seen = now
    #we add the db but we still need to return certain attributes of it so we create a variable
    step = models.Install_Step(**deviceStep.model_dump(), serial_number=serial_number, timestamp=now, started_at = now)
    db.add(step)
    db.commit()
    
    #return schemas.PostDeviceStepRes
    return {"install_step_id": step.id, "timestamp": step.timestamp}

#PATCH | /devices/{serial_number}/step/{step_id}
@app.patch("/devices/{serial_number}/steps/{step_id}", response_model=schemas.PatchStepIDRes)
def patchDeviceStepByStepID(serial_number: str, step_id: int, patchStep: schemas.PatchStepID, db:Session=Depends(get_db), project_id: int=Depends(verify_project_key)):
    now = datetime.now(timezone.utc).isoformat()

    device = db.query(models.Device).filter(serial_number == models.Device.serial_number).first()
    if not device or device.project_id != project_id:
        raise HTTPException(status_code=404, detail="Device not found")
    
    device.last_seen = now

     
    step = db.query(models.Install_Step).filter(models.Install_Step.id == step_id).first()
    
    #check if step exists or that a different device is trying to update its step
    if not step:
        raise HTTPException(status_code=404, detail="Step not found")
    elif step.serial_number != device.serial_number:
        raise HTTPException(status_code=404, detail="Device Serial Number doesn't match")
    
    patchUpdate = patchStep.model_dump(exclude_unset=True)
    for key, value in patchUpdate.items():
        setattr(step, key, value)
    
    #check if its a succeed or failed when we create a step we will start the started_at
    if(patchStep.status == "succeeded" or patchStep.status == "failed"):
        step.finished_at = now
    step.timestamp = now
    
    db.commit()
    db.refresh(step)

    return {"install_step_id": step.id, "timestamp": step.timestamp}

#GET | /devices/{serial_number}/steps
@app.get("/devices/{serial_number}/steps", response_model=list[schemas.DeviceStepModel], dependencies=[Depends(verify_admin_jwt)])
def getStepsBySerial(serial_number: str, skip: int=0, limit: int=100, db:Session=Depends(get_db)):
    return (db.query(models.Install_Step)
            .filter(serial_number == models.Install_Step.serial_number)
            .order_by(models.Install_Step.id)
            .offset(skip).limit(limit).all())

#POST | /projects/{projectID}/app
@app.post("/projects/{projectID}/app", response_model=schemas.PostProjectAppRes, dependencies=[Depends(verify_admin_jwt)])
def postProjectApp(projectID: int, projectApp: schemas.ProjectAppModel, db: Session=Depends(get_db)):
    #check that the project exists
    if not db.query(models.Project).filter(projectID == models.Project.id).first():
        raise HTTPException(status_code=404, detail="Project doesn't exist")
    
    #if that app exists under that projectID
    existingApp = (db.query(models.Project_App)
                   .filter(projectID == models.Project_App.project_id, projectApp.app_name == models.Project_App.app_name)
                   .first())
    if existingApp:
        raise HTTPException(status_code=409, detail=f"App already exists either modify or remove it, {projectApp.app_name}")
    
    #otherwise we add it, create the model, add it, and commit
    newApp = models.Project_App(
        project_id = projectID,
        app_name = projectApp.app_name,
        install_command = projectApp.install_command,
        critical = projectApp.critical,
        install_order = projectApp.install_order
    )
    db.add(newApp)
    db.commit()
    return {"project_app_id": newApp.id}

#GET | /projects/{projectID}/apps
@app.get("/projects/{projectID}/apps", response_model=list[schemas.ProjectAppModel], dependencies=[Depends(verify_admin_jwt)])
def getProjectApps(projectID: int, skip: int=0, limit: int=100, db:Session=Depends(get_db)):
    return (db.query(models.Project_App)
            .filter(projectID == models.Project_App.project_id)
            .order_by(models.Project_App.install_order)
            .offset(skip)
            .limit(limit)).all()
    
#GET | /projects/{projectID}/app/{appName}
@app.get("/projects/{projectID}/app/{appName}", response_model=schemas.ProjectAppModel, dependencies=[Depends(verify_admin_jwt)])
def getProjectAppByName(projectID: int, appName: str, db:Session=Depends(get_db)):
    app = (db.query(models.Project_App)
            .filter(projectID == models.Project_App.project_id, appName == models.Project_App.app_name)
            .first())
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    
    return app

#PATCH | /projects/{projectID}/app/{appName}
@app.patch("/projects/{projectID}/app/{appName}", response_model=schemas.ProjectAppModel, dependencies=[Depends(verify_admin_jwt)])
def patchProjectApp(projectID: int, appName: str, projectApp: schemas.PatchProjectApp, db:Session=Depends(get_db)):
    currentProjectApp = (db.query(models.Project_App)
                  .filter(projectID == models.Project_App.project_id, appName == models.Project_App.app_name)
                  .first())
    
    #if it doesn't exist raise an error
    if not currentProjectApp:
        raise HTTPException(status_code=404, detail="App Doesn't Exist")
    
    for key, value in projectApp.model_dump(exclude_unset=True).items():
        setattr(currentProjectApp, key, value)
        
    db.commit()
    return currentProjectApp
    
#POST | /admin | This will create an admin along with jwt and refresh key return 
# refresh key so that the user can save as SameSite=Strict and httponly
@app.post("/admin", dependencies=[Depends(verify_admin_jwt)])
def postAdmin(admin: schemas.AdminCreate, db:Session=Depends(get_db)):
    #Check if email already exists
    if db.query(models.Admins).filter(admin.email == models.Admins.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    
    #We don't create a JWT and refresh since a different admin added them
    #If it did it'd just go back to the admin that created the account
    #now the one that needs to login so leaving it in login
    passwordHash = hash_admin_passwd(admin.password)
    newAdmin = models.Admins(
        first_name = admin.first_name,
        last_name = admin.last_name,
        email = admin.email,
        password_hash = passwordHash
    ) 
    
    db.add(newAdmin)
    db.commit()
    

# PATCH | /admin | This will update admins first name or last name needs email as identifier
@app.patch("/admin")
def patchAdmin(updatedAdmin: schemas.AdminPatch, db:Session=Depends(get_db), userID:str=Depends(verify_admin_jwt)):
    existingAdmin = (db.query(models.Admins)
                     .filter(userID == models.Admins.id).first())
    
    if not existingAdmin:
        raise HTTPException(status_code=401, detail="Admin doesn't exist")

    for key, value in updatedAdmin.model_dump(exclude_unset=True).items():
        setattr(existingAdmin, key, value)
    
    db.commit()
    

# PATCH | /admin/password | 
# This will update the users password as long as they send their password 
# with the request refresh token and jwt as well as password hash
@app.patch("/admin/password", response_model=schemas.AdminPatchPasswordOut)
def patchAdminPassword(updatedAdmin: schemas.AdminPatchPassword, db:Session=Depends(get_db), userID:str=Depends(verify_admin_jwt)):
    matchingAdmin = (db.query(models.Admins)
                     .filter(userID == models.Admins.id).first())
    
    if not matchingAdmin:
        raise HTTPException(status_code=401, detail="Admin doesn't exist")
    
    try: 
        ph.verify(matchingAdmin.password_hash, updatedAdmin.oldPassword)
    except:
        raise HTTPException(status_code=401, detail="Incorrect Password")
    
    matchingAdmin.password_hash = hash_admin_passwd(updatedAdmin.updatedPassword)

    jwt = genAdminJWT(matchingAdmin.id)
    raw_refresh = gen_key()
    refreshHash = hash_refresh_token(raw_refresh)
    matchingAdmin.refresh_hash= refreshHash
    matchingAdmin.expires_at = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    db.commit()
    return {"jwt": jwt, "raw_refresh": raw_refresh}
    
#POST | /token/refresh | this will refresh the jwt with the refresh 
# token that is stored
@app.post("/token/refresh", response_model=schemas.RefreshTokenOut)
def postRefreshJWT(admin: schemas.RefreshToken, db:Session=Depends(get_db)):
    matchingAdmin = db.query(models.Admins).filter(admin.email == models.Admins.email).first()
    if not matchingAdmin:
        raise HTTPException(status_code=401, detail="Admin doesn't exist")

    hashRefresh = hash_refresh_token(admin.refresh)
    if matchingAdmin.refresh_hash != hashRefresh:
        raise HTTPException(status_code= 401, detail="Incorrect Refresh")
    
    #What if refresh is expired we should log them out
    expiresAt = datetime.fromisoformat(matchingAdmin.expires_at)
    now = datetime.now(timezone.utc)
    if now > expiresAt:
        raise HTTPException(status_code=401, detail="Refresh Expired logging user out")
    
    jwt = genAdminJWT(matchingAdmin.id)
    db.commit()
    
    return {"jwt": jwt}

#| POST | /login | This will log user in if email and password match 
# in the backend it will also generate a new refresh token and jwt | 
@app.post("/login", response_model=schemas.LoginOut)
def postLogin(login: schemas.Login, db:Session=Depends(get_db)):
    matchingAdmin = (db.query(models.Admins)
                     .filter(login.email == models.Admins.email)).first()
    
    try:
        ph.verify(matchingAdmin.password_hash, login.password)
    except:
        raise HTTPException(status=401, detail="Email or password didn't match")  
      
    jwt = genAdminJWT(matchingAdmin.id)
    raw_refresh = gen_key()
    refreshHash = hash_refresh_token(raw_refresh)

    matchingAdmin.refresh_hash = refreshHash
    matchingAdmin.expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    
    db.commit()
    return {"jwt": jwt, "raw_refresh": raw_refresh}

#| POST | /logout | This will invalidate the refresh token |
@app.post("/logout")
def postLogout(logout: schemas.Logout, db:Session=Depends(get_db)):
    hashRefreshToken = hash_refresh_token(logout.raw_refresh)
    matchingAdmin = (db.query(models.Admins)
                     .filter(logout.email == models.Admins.email, hashRefreshToken == models.Admins.refresh_hash)
                     .first())
    
    #Idk how to feel about this one since 
    #The user should have a valid refresh and shouldn't let a random person log them out
    if not matchingAdmin: 
        raise HTTPException(status_code=401, detail="Refresh Token didn't match")
    
    matchingAdmin.refresh_hash = None
    matchingAdmin.expires_at = None
    db.commit()
    
