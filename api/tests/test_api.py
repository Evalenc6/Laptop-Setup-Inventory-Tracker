from fastapi.testclient import TestClient
import jwt
from datetime import datetime, timezone, timedelta
import models
from security import JWT_SECRET_KEY

#Basic API Test
#Create user, login (store JWT and Refresh), post project (save api key),
# get project, post project app, get project app, patch project app
# get project apps, post device, get device by serial, get projects devices,
# post device step
# patch device step by step_id, get devices steps by serial, post admin
# patch admin password, refresh jwt with refresh, logout 
def test_basic_flow(client: TestClient, admin_login, project_post):
    #Login and post project were ran from the headers already 
    #Refresh and jwt in admin_login and project key is the project key
    #testadmin@example.com, adminadmin, Library
    jwt = admin_login["jwt"]
    raw_refresh = admin_login["raw_refresh"]
    projectID = project_post["id"]
    api_key = project_post["api_key"]
    #Get project
    response = client.get("/projects", headers={"Authorization": f"Bearer {jwt}"})
    assert response.status_code == 200
    assert response.json() == [{"id": 1, "name": "Library"}]

    #Post Project App
    response = client.post(f"/projects/{projectID}/app",
                           json={"app_name": "Chrome", "install_command": "winget install Google.Chrome",
                                 "critical": True,"install_order": 1},
                           headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == {"project_app_id": 1}
    
    appName = "Chrome"
    
    #Get Project App
    response = client.get(f"/projects/{projectID}/app/{appName}", headers={"Authorization": f"Bearer {jwt}"})
    assert response.status_code == 200
    assert response.json() == {"app_name": "Chrome", "install_command": "winget install Google.Chrome",
                               "critical": True, "install_order": 1}
    
    #Patch Project App
    response = client.patch(f"/projects/{projectID}/app/{appName}",
                            json={"app_name": "Chrome", "critical": True},
                            headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == {"app_name": "Chrome", "install_command": "winget install Google.Chrome",
                              "critical": True, "install_order": 1}
    
    #Get Project Apps
    response = client.get(f"/projects/{projectID}/apps", headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == [ 
                               {"app_name": "Chrome", "install_command": "winget install Google.Chrome",
                              "critical": True, "install_order": 1 }
                                ]
    
    #Post Device
    response = client.post("/devices",
                           json={
                               "serial_number": "SL2343",
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro"},
                           headers={"Project-API-Key": api_key})
    
    assert response.status_code == 200
    assert response.json() == [{"app_name": "Chrome",
                                "install_command": "winget install Google.Chrome",
                                "critical": True,
                                "install_order": 1}]
    serial_number = "SL2343"
    
    #Get Device By Serial
    response = client.get(f"/devices/{serial_number}",
                          headers={"Authorization": f"Bearer {jwt}"})
    last_seen = response.json()["last_seen"]
    assert response.status_code == 200
    assert response.json() == {"serial_number":  "SL2343",
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro",
                               "project_id": 1,
                               "last_seen": last_seen}
    
    #Get Project Devices
    response = client.get(f"/projects/{projectID}/devices",
                          headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == [{"serial_number":  "SL2343",
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro",
                               "project_id": 1,
                               "last_seen": last_seen}]
    
    #Post Device Step
    response = client.post(f"/devices/{serial_number}/step", 
                          headers={"Project-API-Key": api_key},
                          json={
                              "app_name": "Chrome",
                              "status": 'running',
                              "log_path": "C:/sys32/logpath/Chrome"
                          })
    
    assert response.status_code == 200
    timestamp = response.json()["timestamp"]
    assert response.json() == {"install_step_id": 1, "timestamp": timestamp}
    step_id = response.json()["install_step_id"]
    
    #Patch Device Step by Step_ID
    response = client.patch(f"/devices/{serial_number}/steps/{step_id}",
                            headers={"Project-API-Key": api_key},
                            json={
                                "status": "succeeded",
                            })
    
    assert response.status_code == 200
    timestamp = response.json()["timestamp"]
    assert response.json() == {"install_step_id": 1, "timestamp": str(timestamp)}
    
    #Get devices steps by serial
    response = client.get(f"/devices/{serial_number}/steps",
                            headers={"Authorization": f"Bearer {jwt}"})

    assert response.status_code == 200
    assert response.json() == [{"id": 1,
                              "serial_number": serial_number,
                              "app_name": "Chrome",
                              "status": "succeeded",
                              "log_path": "C:/sys32/logpath/Chrome",
                              "timestamp": timestamp}]
    
    #Post admin
    response = client.post(f"/admin",
                           headers={"Authorization": f"Bearer {jwt}"},
                           json={"first_name": "test",
                                 "last_name": "admin2",
                                 "email": "testadmin2@example.com",
                                 "password": "adminadmin2"})
    assert response.status_code == 200
    
    #Patch admin password
    response = client.patch("/admin/password",
                            headers={"Authorization": f"Bearer {jwt}"},
                            json={"updatedPassword":"newadminpassword",
                                  "oldPassword": "adminadmin",
                                  "email": "testadmin@example.com"})
    
    assert response.status_code == 200
    raw_refresh = response.json()["raw_refresh"]
    #Post refresh jwt with refresh
    response = client.post(f"/token/refresh",
                           json={"email": "testadmin@example.com",
                                 "refresh": raw_refresh})

    assert response.status_code == 200
    #This just checks that the jwt did get returned I believe
    assert response.json()["jwt"]
    
    #Logout
    response = client.post("/logout",
                           json={"email": "testadmin@example.com",
                                 "raw_refresh": raw_refresh})
    
    assert response.status_code == 200
    
    #Check second admin exists
    response = client.post("/login",
                           json = {"email": "testadmin2@example.com",
                                   "password": "adminadmin2"})
    
    assert response.status_code == 200
    #Check that patch admin password updated
    response = client.post("/login",
                           json ={"email": "testadmin@example.com",
                                  "password": "newadminpassword"})
    assert response.status_code == 200
#Unique Test Cases 

#Project A's key trying to add or update steps for a device in project B
def test_devicemismatch(client: TestClient, admin_login, project_post):
    #Login and post project were ran from the headers already 
    #Refresh and jwt in admin_login and project key is the project key
    #testadmin@example.com, adminadmin, library
    jwt = admin_login["jwt"]
    apiKeyA = project_post["api_key"]

    secondProjectName = "logistics"
    #Create another project with admin login 
    response = client.post("/projects",
                           headers={"Authorization": f"Bearer {jwt}"},
                           json={"name": secondProjectName})
    
    assert response.status_code == 201
    apiKeyB = response.json()["api_key"]
    assert response.json() == {"id": 2,
                             "name": "logistics",
                             "api_key": apiKeyB}
    projectIDB = 2
    #Post a Project App
    response = client.post(f"/projects/{projectIDB}/app",
                           json={"app_name": "Chrome", "install_command": "winget install Google.Chrome",
                                 "critical": True,"install_order": 1},
                           headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == {"project_app_id": 1}
    
    appName = "Chrome"
    
    #Create a device under project B
    serial_number = "SL2343"
    response = client.post("/devices",
                           json={
                               "serial_number": serial_number,
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro"},
                           headers={"Project-API-Key": apiKeyB})
    
    assert response.status_code == 200
    assert response.json() == [{"app_name": appName,
                                "install_command": "winget install Google.Chrome",
                                "critical": True,
                                "install_order": 1}]
    #Post the step
    response = client.post(f"/devices/{serial_number}/step", 
                              headers={"Project-API-Key": apiKeyB},
                              json={
                                  "app_name": "Chrome",
                                  "status": 'running',
                                  "log_path": "C:/sys32/logpath/Chrome"
                              })
    
    assert response.status_code == 200
    timestamp = response.json()["timestamp"]
    assert response.json() == {"install_step_id": 1, "timestamp": timestamp}
    step_id = response.json()["install_step_id"]

    #API Key shouldn't allow a different api key update the device 
    response = client.patch(f"/devices/{serial_number}/steps/{step_id}",
                            headers={"Project-API-Key": apiKeyA},
                            json={
                                "status": "succeeded",
                            })
    
    assert response.status_code == 404
    
#A device updating another device's step
def test_updatingAnotherDeviceStep(client: TestClient, admin_login, project_post):
    jwt = admin_login["jwt"]
    projectID = project_post["id"]
    api_key = project_post["api_key"]
    
    #Post a Project App
    response = client.post(f"/projects/{projectID}/app",
                           json={"app_name": "Chrome", "install_command": "winget install Google.Chrome",
                                 "critical": True,"install_order": 1},
                           headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == {"project_app_id": 1}
    
    appName = "Chrome"
    
    #Create a device under project
    serial_number = "SL2343"
    response = client.post("/devices",
                           json={
                               "serial_number": serial_number,
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro"},
                           headers={"Project-API-Key": api_key})

    assert response.status_code == 200
    assert response.json() == [{"app_name": appName,
                                "install_command": "winget install Google.Chrome",
                                "critical": True,
                                "install_order": 1}]
    
    #Create another device under project
    serial_number2 = "SL2344"
    response = client.post("/devices",
                           json={
                               "serial_number": serial_number2,
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro"},
                           headers={"Project-API-Key": api_key})
    assert response.status_code == 200
    assert response.json() == [{"app_name": appName,
                                "install_command": "winget install Google.Chrome",
                                "critical": True,
                                "install_order": 1}]
    
    #Post the step
    response = client.post(f"/devices/{serial_number}/step", 
                              headers={"Project-API-Key": api_key},
                              json={
                                  "app_name": "Chrome",
                                  "status": 'running',
                                  "log_path": "C:/sys32/logpath/Chrome"
                              })
    
    assert response.status_code == 200
    timestamp = response.json()["timestamp"]
    assert response.json() == {"install_step_id": 1, "timestamp": timestamp}
    step_id1 = response.json()["install_step_id"]

    #Update another devices step
    response = client.patch(f"/devices/{serial_number2}/steps/{step_id1}",
                                headers={"Project-API-Key": api_key},
                                json={
                                    "status": "succeeded",
                                })
        
    assert response.status_code == 404
    #I should check that it returns the correct detail but idk how to do this
    
    #Updating a stepid that doesn't exist
    response = client.patch(f"/devices/{serial_number2}/steps/{3}",
                                    headers={"Project-API-Key": api_key},
                                    json={
                                        "status": "succeeded",
                                    })
            
    assert response.status_code == 404
    
    
#A step for an app that isn't in the project
def test_projectStepMismatch(client: TestClient, admin_login, project_post):
    jwt = admin_login["jwt"]
    api_key = project_post["api_key"]
    projectID = project_post["id"]


    #Post a Project App
    response = client.post(f"/projects/{projectID}/app",
                           json={"app_name": "Chrome", "install_command": "winget install Google.Chrome",
                                 "critical": True,"install_order": 1},
                           headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == {"project_app_id": 1}
    
    appName = "Chrome"

    #Create a device under project
    serial_number = "SL2343"
    response = client.post("/devices",
                            json={
                                "serial_number": serial_number,
                                "model": "Latitude 5450",
                                "windows_version": "24H2",
                                "windows_edition": "Microsoft Windows 11 Pro"},
                            headers={"Project-API-Key": api_key})
    
    assert response.status_code == 200
    assert response.json() == [{"app_name": appName,
                                "install_command": "winget install Google.Chrome",
                                "critical": True,
                                "install_order": 1}]
    
    #Creating a device step with a project that doesn't contain that app
    response = client.post(f"/devices/{serial_number}/step", 
                          headers={"Project-API-Key": api_key},
                          json={
                              "app_name": "Microsoft Teams",
                              "status": 'running',
                              "log_path": "C:/sys32/logpath/Chrome"
                          })
    
    assert response.status_code == 401
#Creating the same project twice (expect 409)
def test_duplicateProject(client:TestClient, admin_login, project_post):
    jwt = admin_login["jwt"]
    
    response = client.post("/projects",
                        headers={"Authorization": f"Bearer {jwt}"},
                        json={"name": "Library"})
    
    assert response.status_code == 409
    
#Logging in with the same email different capitalization
def test_capitalEmails(client: TestClient, admin_login, project_post):
    raw_refresh = admin_login["raw_refresh"]
    #Logout user 
    response = client.post("/logout",
                           json={"email": "testadmin@example.com",
                                 "raw_refresh": raw_refresh})
    
    assert response.status_code == 200
    
    #Log them in with alternating capitalized characters
    response = client.post("/login",
                           json ={"email": "tEsTaDmIn@ExAmPlE.CoM",
                                  "password": "adminadmin"})
    assert response.status_code == 200
    
#An expired refresh token
def test_expiredRefreshToken(client: TestClient, admin_login, db_session):
    #
    email = "TESTADMIN@EXAMPLE.COM"
    admin = db_session.query(models.Admins).filter(models.Admins.email == email).first()
    admin.expires_at = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    db_session.commit()    
    
    response = client.post("/token/refresh",
                           json={"email": email,
                                 "refresh": admin_login["raw_refresh"]})
    
    assert response.status_code == 401
    assert response.json()["detail"] == "Refresh Expired logging user out"
    
#An expired JWT
def test_expiredJWT(client: TestClient, admin_login):
    #testadmin@example.com, adminadmin, Library
    #We can remake it with the secret imported into this test class
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc)-timedelta(seconds=1)},
        JWT_SECRET_KEY, algorithm="HS256",
        )
    
    response=client.get("/projects",headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid Token"
    
#Logging out, then trying to use that refresh token (expect 401)
def test_loggedOutRefresh(client: TestClient, admin_login):
    # adminadmin, Library
    email = "testadmin@example.com"
    raw_refresh = admin_login["raw_refresh"]
    
    response = client.post("/logout",json={"email": email, "raw_refresh": raw_refresh})
    assert response.status_code == 200
    
    response = client.post("/token/refresh",
                           json={"email": email,
                                 "refresh": raw_refresh})
    
    assert response.status_code == 401
    assert response.json()["detail"] == "Refresh Error"

def test_IncorrectEmailAndPassword(client: TestClient, admin_login):
    correctEmail = "testadmin@example.com"
    inCorrectEmail = "admin@example.com"
    correctPassword = "adminadmin"
    inCorrectPassword = "testadmin@example.com"

    response = client.post("/login",
                           json={"email": inCorrectEmail,
                                 "password": correctPassword})
    
    assert response.status_code == 401
    assert response.json()["detail"] == "Email or password didn't match"
    
    response = client.post("/login",
                               json={"email": correctEmail,
                                     "password": inCorrectPassword})
    
    assert response.status_code == 401
    assert response.json()["detail"] == "Email or password didn't match"


def test_UppercaseAdmin(client: TestClient, admin_login):
    jwt = admin_login["jwt"]
    #Post admin
    response = client.post(f"/admin",
                           headers={"Authorization": f"Bearer {jwt}"},
                           json={"first_name": "test",
                                 "last_name": "admin2",
                                 "email": "tesTaDmin2@example.com",
                                 "password": "adminadmin2"})
    assert response.status_code == 200
    
    response = client.post("/login",
                        json = {"email": "testadmin2@example.com",
                                "password": "adminadmin2"})
    assert response.status_code == 200
    
def test_notExistingDevice(client: TestClient, admin_login, project_post):
    #Login and post project were ran from the headers already 
    #Refresh and jwt in admin_login and project key is the project key
    #testadmin@example.com, adminadmin, Library
    jwt = admin_login["jwt"]
    projectID = project_post["id"]
    api_key = project_post["api_key"]
    #Post Project App
    appName = "Chrome"
    response = client.post(f"/projects/{projectID}/app",
                           json={"app_name": appName, "install_command": "winget install Google.Chrome",
                                 "critical": True,"install_order": 1},
                           headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == {"project_app_id": 1}
    
    secondProjectName = "logistics"
    response = client.post("/projects",
                        headers={"Authorization": f"Bearer {jwt}"},
                        json={"name": secondProjectName})
    
    assert response.status_code == 201
    apiKeyB = response.json()["api_key"]
    assert response.json() == {"id": 2,
                             "name": "logistics",
                             "api_key": apiKeyB}
    projectIDB = 2

    #Post Device
    response = client.post("/devices",
                           json={
                               "serial_number": "SL2343",
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro"},
                           headers={"Project-API-Key": api_key})
    
    assert response.status_code == 200
    assert response.json() == [{"app_name": appName,
                                "install_command": "winget install Google.Chrome",
                                "critical": True,
                                "install_order": 1}]
    serial_number = "SL2343"
    #Post Device Step
    response = client.post(f"/devices/{serial_number}/step", 
                          headers={"Project-API-Key": api_key},
                          json={
                              "app_name": appName,
                              "status": 'running',
                              "log_path": "C:/sys32/logpath/Chrome"
                          })
    
    assert response.status_code == 200
    timestamp = response.json()["timestamp"]
    assert response.json() == {"install_step_id": 1, "timestamp": timestamp}
    step_id = response.json()["install_step_id"]
    
    #Incorrect Serial Number
    incorrectSerial = "SL2344"
    response = client.patch(f"/devices/{incorrectSerial}/steps/{step_id}",
                            headers={"Project-API-Key": api_key},
                            json={
                                "status": "succeeded",
                            })
    
    assert response.status_code == 404
    assert response.json()["detail"] == f"Device {incorrectSerial} doesn't exist"
    
    #Incorrect Project ID 
    incorrectSerial = "SL2344"
    response = client.patch(f"/devices/{serial_number}/steps/{step_id}",
                            headers={"Project-API-Key": apiKeyB},
                            json={
                                "status": "succeeded",
                            })
    
    assert response.status_code == 404
    assert response.json()["detail"] == "Device is not part of Project"

def test_adminCases(client: TestClient, admin_login):
    #Login and post project were ran from the headers already 
    #Refresh and jwt in admin_login and project key is the project key
    #testadmin@example.com, adminadmin, Library
    jwt = admin_login["jwt"]

    #Uppercase
    response = client.post(f"/admin",
                           headers={"Authorization": f"Bearer {jwt}"},
                           json={"first_name": "test",
                                 "last_name": "admin",
                                 "email": "testadmin@example.com",
                                 "password": "adminadmin2"})
    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"
    
    #Random spaces in email
    response = client.post(f"/admin",
                           headers={"Authorization": f"Bearer {jwt}"},
                           json={"first_name": "test",
                                 "last_name": "admin2",
                                 "email": " testadmin@example.com ",
                                 "password": "adminadmin2"})
    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"

    #Not the correct email constraints
    response = client.post(f"/admin",
                           headers={"Authorization": f"Bearer {jwt}"},
                           json={"first_name": "test",
                                 "last_name": "admin2",
                                 "email": "tes tadmin@example.com ",
                                 "password": "adminadmin2"})
    assert response.status_code == 422

