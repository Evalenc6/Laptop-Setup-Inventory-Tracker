#API and SQLite imports
import hmac

from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import engine, get_db
import models, schemas
from datetime import datetime, timezone, timedelta

from security import (gen_key,hash_api_key,hash_refresh_token,hash_admin_passwd
                      ,genAdminJWT,verify_admin_jwt,verify_admin_password
                      ,verify_project_key)
#models created in SQLite
models.Base.metadata.create_all(bind=engine)


#Starting api
app = FastAPI()
def cleanEmail(email: str):
    return email.strip().upper()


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

#GET | /projects/{projectID}/devices
@app.get("/projects/{projectID}/devices", response_model=list[schemas.DeviceOut], dependencies=[Depends(verify_admin_jwt)])
def getProjectDevices(projectID: int, skip: int=0, limit: int=100, db:Session=Depends(get_db)):
    return (db.query(models.Device)
            .filter(projectID==models.Device.project_id)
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
    #We also need to check if the app_name is part of that project just to make sure 
    #Its not starting something it shouldn't be.
    if not (db.query(models.Project_App)
            .filter(project_id == models.Project_App.project_id, deviceStep.app_name == models.Project_App.app_name)
            .first()):
        raise HTTPException(status_code=401, detail="Project doesn't have that app")
    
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
    if not device:
        raise HTTPException(status_code=404, detail=f"Device {serial_number} doesn't exist")
    elif device.project_id != project_id:
        raise HTTPException(status_code=404, detail="Device is not part of Project")
    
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
    #Check if email already exists and uppercase check
    cleanedEmail = cleanEmail(admin.email)
    if db.query(models.Admins).filter(cleanedEmail == models.Admins.email).first():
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
    
    if not (verify_admin_password(matchingAdmin.password_hash,updatedAdmin.oldPassword)):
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
    cleanedEmail = cleanEmail(admin.email)
    matchingAdmin = db.query(models.Admins).filter(cleanedEmail == models.Admins.email).first()
    if not matchingAdmin:
        raise HTTPException(status_code=401, detail="Admin doesn't exist")
    if not matchingAdmin.refresh_hash:
        raise HTTPException(status_code=401, detail="Refresh Error")
    
    hashRefresh = hash_refresh_token(admin.refresh)
    if not hmac.compare_digest(matchingAdmin.refresh_hash, hashRefresh):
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
    #All emails are now stored all in uppercase
    cleanedEmail = cleanEmail(login.email)
    matchingAdmin = (db.query(models.Admins)
                     .filter(cleanedEmail == models.Admins.email)).first()
    #I left it as the same message since I dont want malicous users to probe the databasse
    #with what emails exists.
    if not matchingAdmin:
        raise HTTPException(status_code=401, detail="Email or password didn't match")
    if not (verify_admin_password(matchingAdmin.password_hash,login.password)):
        raise HTTPException(status_code=401, detail="Email or password didn't match")  

    jwt = genAdminJWT(matchingAdmin.id)
    raw_refresh = gen_key()
    refreshHash = hash_refresh_token(raw_refresh)

    matchingAdmin.refresh_hash = refreshHash
    matchingAdmin.expires_at = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    
    db.commit()
    return {"jwt": jwt, "raw_refresh": raw_refresh}

#| POST | /logout | This will invalidate the refresh token |
@app.post("/logout")
def postLogout(logout: schemas.Logout, db:Session=Depends(get_db)):
    hashRefreshToken = hash_refresh_token(logout.raw_refresh)
    cleanedEmail = cleanEmail(logout.email)
    matchingAdmin = (db.query(models.Admins)
                     .filter(cleanedEmail == models.Admins.email, hashRefreshToken == models.Admins.refresh_hash)
                     .first())
    
    #Idk how to feel about this one since 
    #The user should have a valid refresh and shouldn't let a random person log them out
    if not matchingAdmin: 
        raise HTTPException(status_code=401, detail="Refresh Token didn't match")
    
    matchingAdmin.refresh_hash = None
    matchingAdmin.expires_at = None
    db.commit()
    
