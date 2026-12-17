from createadmin import test_bootstrap_admin
from fastapi.testclient import TestClient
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
    #testadmin@example.com, adminadmin, library
    jwt = admin_login["jwt"]
    raw_refresh = admin_login["raw_refresh"]
    projectID = project_post["id"]
    api_key = project_post["api_key"]
    #Get project
    response = client.get("/projects", headers={"Authorization": f"Bearer {jwt}"})
    assert response.status_code == 200
    assert response.json() == {{"id": 1, "name": "library"}}

    #Post Project App
    response = client.post(f"/projects/{projectID}/app",
                           json={"app_name": "chrome", "install_command": "winget install Google.Chrome",
                                 "critical": True,"install_order": 1},
                           headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == {"project_app_id": 1}
    
    appName = "chrome"
    
    #Get Project App
    response = client.get(f"/projects/{projectID}/app/{appName}", headers={"Authorization": f"Bearer {jwt}"})
    assert response.status_code == 200
    assert response.json() == {"app_name": "chrome", "install_command": "winget install Google.Chrome",
                               "critical": True, "install_order": 1}
    
    #Patch Project App
    response = client.patch(f"/projects/{projectID}/app/{appName}",
                            json={"app_name": "Chrome", "critical": True},
                            headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == {"app_name": "Chrome", "install_command": "winget install Google.Chrome",
                              "critical": True, "isntall_order": 1}
    
    #Get Project Apps
    response = client.get(f"/projects/{projectID}/apps", headers={"Authorization": f"Bearer {jwt}"})
    
    assert response.status_code == 200
    assert response.json() == { 
                               {"app_name": "Chrome", "install_command": "winget install Google.Chrome",
                              "critical": True, "isntall_order": 1 }
                               }
    
    #Post Device
    response = client.post("/devices",
                           json={
                               "serial_number": "SL2343",
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro"},
                           headers={"Project-API-Key": api_key})
    
    assert response.status_code == 200
    assert response.json() == {{"app_name": "Chrome",
                                "install_command": "winget install Google.Chrome",
                                "critical": True,
                                "install_order": 1}}
    serial_number = "SL2343"
    
    #Get Device By Serial
    response = client.get(f"/devices/{serial_number}",
                          headers={"Authorization": f"Bearer {jwt}"})
    last_seen = response["last_seen"]
    assert response == 200
    assert response.json() == {"serial_number":  "SL2343",
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro",
                               "project_id": 1,
                               "last_seen": last_seen}
    
    #Get Project Devices
    response = client.get(f"/projects/{projectID}/devices",
                          headers={"Authorization": f"Bearer {jwt}"})
    
    assert response == 200
    assert response.json() == {{"serial_number":  "SL2343",
                               "model": "Latitude 5450",
                               "windows_version": "24H2",
                               "windows_edition": "Microsoft Windows 11 Pro",
                               "project_id": 1,
                               "last_seen": last_seen}}
    #Post Device Step
    
    #Patch Device Step by Step_ID
    
    #Get devices steps by serial
    
    #Post admin
    
    #Patch admin password
    
    #Post refresh jwt with refresh
    
    #Logout
#Unique Test Cases 

#Project A's key trying to add or update steps for a device in project B

#A device updating another device's step

#A step for an app that isn't in the project

#Creating the same project twice (expect 409)

#Logging out, then trying to use that refresh token (expect 401)

#Logging in with the same email different capitalization

#An expired refresh token

#An expired JWT