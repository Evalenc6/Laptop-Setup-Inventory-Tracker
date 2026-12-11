# Laptop-Setup-Inventory-Tracker v1
This project will do something simple, grab device information, upload device info, install required apps, update device status, create an inventory dashboard.


# How It Works 
Scripts that will download system/device information and save them to a JSON file using an admin run

1. FastAPI is created to receive the post request POST /device with a project id on file maybe this will return a config file that lists what the device will download 

2. SQLite will store the post request with the device information

3. Config file will start installs onto the device, when a part finishes it'll send a status update with PATCH /status request telling it finished with a log file uploaded as well. If it fails it'll send an update on the failure, if its an important step it'll stop the rest of the download and will need human intervention to check the log that was sent with the PATCH /status.

4. Frontend will have a dashboard with projects, projects are a group of devices for a certain person/purpose (Library, County Building, etc.) 

5. Each device will have system info, app downloads, logs, 



## Possible Features

- Give the person uploading the machines the ability to SSH or remote into the device to try and fix the problem without having to go to the device directly if possible. Would probably be the first thing to download.
- After finishing the script it has a background process that monitors the device to make sure it stays up to date and a different dashboard that lists all out of date computers


# Tech Stack
 - SQLite to hold information
 - FastAPI to handle requests
 - Store locally later use Blob Storage to store Logs
 - React on Frontend to show all of the information to frontend 

## Database Schema 

**Device**
| Column | Type | Note |
| :-|:-:|:- |
| Serial Number (Key) | TEXT | Unique identifier in all devices |
| Model | TEXT | Type of device that is being added (ex. Latitude 5450 or Micro) |
| Windows Version  | TEXT| Version of the device incase it needs to update before installing apps |
| Windows Edition | TEXT | Edition of the windows version | 
| Project ID (FK) | INTEGER | the device belongs to this project id |
| Last Seen | TEXT | Reports when the last time a device interacted with the API |  

**Project**
| Column | Type | Note |
| :-|:-:|:- |
| ID (Key) | INTEGER | unique project id generated when created |
| Name  | TEXT | name of the project |
| API Key Hash (Unique) | TEXT | hashed version of the API key |


**Install Step** 
| Column | Type | Note |
| :-|:-:|:- |
| ID (Key) | INTEGER | Unique id to install step |
| Serial Number (Reference Device) | TEXT | Serial number of the device that posted the install |
| App Name | TEXT | Name of the app that is attached to the step |
| Status | TEXT | pending, running, succeeded and failed check this text at FASTAPI |
| Log Path | TEXT | Shows the log path saved locally but later will show it in blob storage |
| Timestamp | TEXT (ISO-FORMAT) | What time the install step was posted |


**Project App** 
| Column | Type | Note |
| :-|:-:|:- |
| ID (KEY) | INTEGER | Unique ID for the apps for the project |
| Project ID (Foreign Key) | INTEGER | Project name that this app is for |
| App Name (Unique) | TEXT | Name of the application that is installed with this command|
| Install Command | TEXT | Long string of a powershell commands used to download the app |
| Critical | BOOLEAN | says if its a critical download and nothing else can download while this one is going |
| Install Order | INTEGER | What order the apps are to be installed in |

**Admins**
| Column | Type | Note |
| :-|:-:|:- |
| ID (Key) | Integer | This is the person that the key is handeled by that can add projects and add users to his API | 
| First Name | Text | Users first name |
| Last Name | Text | Users last name | 
| Email (Unique) | Text | Users email address |
| Password Hash | Text | This is the hashed password that will generate a JWT token that will authorize access to create other admins and projects and update projects. |
| Refresh Hash | TEXT | The refresh has that is used to refresh jwt, remake a new refresh hash |
| Expires At | TEXT (ISO-FORMAT) | This will let us know when the refresh token expires |
# API Endpoints 

**Backend** 
All requests require an Admin API key and adding anything to project needs project API Key
| Request Type | Endpoint | What it does |
|:-|:-|:-|
| POST | /project | Create a project (admin only); returns its ID and API key |
| GET | /projects | List all projects |
| GET | /projects/{id}/devices | List devices in a project |
| POST | /devices | Device registers itself; returns its install config |
| GET | /devices/{serial} | One device's info and summary |
| POST | /devices/{serial}/step | Start an install step |
| PATCH | /devices/{serial}/step/{step_id} | Update a step's status and upload its log |
| GET | /devices/{serial}/steps | A device's step history, in order |
| POST | /project/{projectID}/app | Add a app to the project with the command needed to run it | 
| GET | /projects/{projectID}/apps | Gets all of the apps included in a project in order of critical and step | 
| GET | /projects/{projectID}/app/{appName} | Gets the apps included in a project | 
| PATCH | /projects/{projectID}/app/{appName} | Edit a part of the project app configuration| 
| POST | /admin | This will create an admin along with jwt and refresh key return refresh key so that the user can save as SameSite=Strict and httponly |
| PATCH | /admin | This will update admins first name or last name | 
| PATCH | /admin/password | This will update the users password as long as they send their password with the request | 
| POST | /token/refresh | This will refresh the jwt with the refresh token that is stored |
| POST | /login | This will log user in if email and password match in the backend it will also generate a new refresh token and jwt | 
| POST | /logout | This will invalidate the refresh token |

 Security (Not all of this is gonna be in the first version) 
1. Only an admin login should be able to create projects or edit apps. (Not done)
2. The project API key should only let a device send its own data. (Can be done)
3. Store the API keys hashed, the same way you'd store passwords Using HMAC-SHA256. (Can be done)
4. With Last Seen column in device table, the dashboard can compare a device's status against the time to detect frozen or failed devices.
5. Admins will need to have a login
6. Admins will have a refresh key and jwt

# ER Diagram of current 

# Basic API Tests - using this to order the tests
| Endpoint | What to do to test | Prior reqs | 
| :- | :-: | :- | 
| POST/project (Works)| Run endpoint with admin JWT and Name for project | admin jwt |
| GET/projects (Works)| Run endpoint with admin JWT | admin jwt |
| GET/projects/{id}/devices (Works) | Run endpoint with admin JWT | admin jwt|
| POST/devices (Works) | Run the ednpoint with project api key | project api key |
| GET/devices/{serial} (Works) | Run endpoint with admin jwt | admin jwt |
| POST/devices/{serial}/step (Works)| Run endpoint with project api key | device added to project and project api key |
| PATCH/devices/{serial}/step/{step_id} (Works)| Run endpoint with project api key | step created and step_id saved |
| GET/devices/{serial}/steps (Works)| Run endpoint with admin jwt | add device to project |
| POST/project/{projectID}/app (Works)| Run endpoint with admin jwt | project already made|
| GET/projects/{projectID}/apps (Works)| Run endpoint with admin jwt | should run with and without apps |
| GET/projects/{projectID}/app/{appName} (Works)| Run endpoint with admin jwt and new app components | project made and app made |
| PATCH/projects/{projectID}/app/{appName} (Works)| Run endpoint with admin jwt and app updated components | project made and app made |
| POST/admin (Works)| Run endpoint with admin jwt | admin made |
| PATCH/admin/password (Works)| Run endpoint with jwt and password | admin made and login |
| POST/token/refresh (Works)| Run endpoint with refresh token | admin made and jwt saved when logged in |
| POST/login (Works) | Run endpoint with username password | admin made |
| POST/logout (Works)| Run endpoint with email and refresh token | admin made |

Once we check if all work nomally we will go through scenarios to test each case

# Unique Test Cases gonna create a TestClient with pytest
- Project A's key trying to add or update steps for a device in project B
- A device updating another device's step
- Your new check: a step for an app that isn't in the project
- Creating the same project twice (expect 409)
- Logging out, then trying to use that refresh token (expect 401)
- Logging in with the same email in different capitalization
- An expired refresh token
- An exipred JWT