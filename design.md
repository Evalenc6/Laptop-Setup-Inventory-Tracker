# Laptop-Setup-Inventory-Tracker
This project will do something simple, grab device information, upload device info, download required apps, update device status, create a inventory dashboard.


# A delved in process
Scripts that will download system/device information and save them to a JSON file using an admin run

-> FastAPI is created to receive the post request /postDevice with a project id on file maybe this will return a config file that lists what the device will download 

--> SQLite will store the post request with the device information

---> Config file will start downloads onto the device, when a part finishes it'll send an status update with /updateStatus request telling it finished with a log file uploaded as well. If it fails it'll send an update on the failure, if its an important step it'll stop the rest of the download and will need human intervention to check the log that was sent with the /updateStatus.

----> Frontend will have an dashboard with projects, projects are a group of devices for a certain person/purpose (Library, County Building, etc.) 

-----> Each device will have system info, app downloads, logs, 



## Possible Features

- Give the person uploading the machines the ability to SSH or remote into the device to try and fix the problem without having to go to the device directly if possible. Would probably be the first thing to download.
- After finishing the script it has a background process that monitors the device to make sure it stays up to date and a different dashboard that lists all out of date computers


# Tech Stack
 - SQLite to hold information
 - FastAPI to handle requests
 - Blob Storage to store Logs
 - React on Frontend to show all of the information to frontend 

## Database Schema 

Device
| Service Number (Key) | Device Type (String) | Windows Version (String) | Project ID (FK)| Status (List of download name and status and maybe a route to blob storage for log)| 

Project
| Project ID (Key) | Project Name (String) | Apps to Download (List of download commands) |


