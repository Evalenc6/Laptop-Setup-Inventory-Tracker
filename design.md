# Laptop-Setup-Inventory-Tracker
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
| Serial Number (Key) | String| Unique identifier in all devices |
| Device Type (String) | BigString | Type of device that is being added (ex. Latitude 5450 or Micro) |
| Windows Version (String) | BigString| Version of the device incase it needs to update before installing apps |
| Project ID (FK) | int32 | the device belongs to this project id |


**Project**
| Column | Type | Note |
| :-|:-:|:- |
| Project ID (Key) | int32 | unique project id generated when created |
| Project Name (String) | BigString | name of the project |
| API Key (Unique) | BigString| a randomized token that allows the device to upload data to the project tables it only works for this project |


**Install Step** 
| Column | Type | Note |
| :-|:-:|:- |
| ID (Key) | Int32 | Unique id to install step |
| Serial Number (Reference Device) | BigString | Serial number of the device that posted the install |
| App Name | BigString | Name of the app that is attached to the step |
| Status | BigString | Maybe need to normalize this as to only allow only a few possible statuses for a device|
| Log Path | BigString | Shows the log path saved locally but later will show it in blob storage |
| Timestamp | Time | What time the install step was posted |


**Project App** 
| Column | Type | Note |
| :-|:-:|:- |
| Project ID (Foreign Key) | Int32| Project name that this app is for |
| App Name | BigString| Name of the application that is installed with this command|
| Install Command | BigString | Long string of a bash command used to download the app |
| Critical Level | BigString| Same thing with the status from install table |
| Order | Int32 | What order the apps are to be installed in |


# API Endpoints 

Backend 
| Request Type | Endpoint | What it does | 
| :-|:-:|:- |
| POST | device | When a device runs the script inside usb drive |
| POST | installStep | Adds a install step status with the information |
| POST | project | Adds a project with only a name parameter and backend generates API token and id |
| PATCH | status | When a device finishes steps it uses this method to update its status and logs|
| GET | deviceSummary | Returns devices status |
| GET | projectIDDevices | Returns all the devices in a project |
| GET | projects | Returns all projects that are available to view |
| GET | status | takes in a serial number for the device and finds the time stamps in order and its information in the table | 
