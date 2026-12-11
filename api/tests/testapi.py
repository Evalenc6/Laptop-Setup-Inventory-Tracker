from createadmin import test_bootstrap_admin
from fastapi.testclient import TestClient
#Basic API Test
#Create user, login (store JWT and Refresh), post project (save api key),
# get project, post project app, get project app, patch project app
# get project apps, post device, get device by serial, get projects devices,
# post device step
# patch device step by step_id, get devices steps by serial, post admin
# patch admin password, refresh jwt with refresh, logout 
def test_basic_flow(client: TestClient, admin_login, project_key):
    #Login and post project were ran from the headers already 
    #Refresh and jwt in admin_login and project key is the project key
    #testadmin@example.com, adminadmin, library

    #Get project
    
    #Post Project App
    
    #Get Project App
    
    #Patch Project App
    
    #Get Project Apps
    
    #Post Device
    
    #Get Device By Serial
    
    #Get Project Devices
    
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