#This line gives the user a prompt if they don't run it as admin
if (!([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

try{
    $outputDir = Join-Path $PSScriptRoot "outputs"
    New-Item -ItemType Directory -Path $outputDir -Force | Out-Null


    # Query WMI/CIM classes for hardware and OS details
    $Bios = Get-CimInstance -ClassName Win32_BIOS
    $Chassis = Get-CimInstance -ClassName Win32_SystemEnclosure
    $CompSys = Get-CimInstance -ClassName Win32_ComputerSystem
    $OS = Get-CimInstance -ClassName Win32_OperatingSystem

    # Get friendly Windows Display Version (e.g., 22H2, 23H2, 24H2) from Registry
    $DisplayVersion = (Get-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion" -Name DisplayVersion -ErrorAction SilentlyContinue).DisplayVersion

    # Map numeric ChassisTypes to human-readable device types
    $ChassisMap = @{
        3  = "Desktop"
        4  = "Low Profile Desktop"
        6  = "Mini Tower"
        7  = "Tower"
        8  = "Portable"
        9  = "Laptop"
        10 = "Notebook"
        11 = "Hand Held"
        13 = "All in One"
        14 = "Sub Notebook"
        30 = "Tablet"
        31 = "Convertible"
        32 = "Detachable"
    }

    $ChassisCode = $Chassis.ChassisTypes[0]
    $DeviceType = if ($ChassisMap.ContainsKey([int]$ChassisCode)) { 
        $ChassisMap[[int]$ChassisCode] 
    } else { 
        "Other ($ChassisCode)" 
    }

    $serialNumber = $Bios.SerialNumber.Trim()
    if ($serialNumber -eq "ToBeFilledByO.E.M" -or $serialNumber -eq "SystemSerialNumber" -or $serialNumber -eq "None" ){
        $serialNumber = (Get-CimInstance Win32_ComputerSystemProduct).UUID
    }

    $device = [ordered]@{
        SerialNumber   = $serialNumber
        Manufacturer   = $CompSys.Manufacturer
        Model          = $CompSys.Model
        DeviceType     = $DeviceType
        WindowsEdition = $OS.Caption
        WindowsVersion = $DisplayVersion
        BuildNumber    = $OS.BuildNumber
    }
    $outputFile = Join-Path $outputDir "$serialNumber.json"
    $device | ConvertTo-Json -Depth 10 | Set-Content -Path $outputFile -Encoding UTF8
}
catch{
    Write-Host $_ -ForegroundColor Red
}finally{
    Read-Host "Press Enter to Exit"
}