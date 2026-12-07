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
    $CompSys = Get-CimInstance -ClassName Win32_ComputerSystem
    $OS = Get-CimInstance -ClassName Win32_OperatingSystem

    # Get friendly Windows Display Version (e.g., 22H2, 23H2, 24H2) from Registry
    $DisplayVersion = (Get-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion" -Name DisplayVersion -ErrorAction SilentlyContinue).DisplayVersion

    $serialNumber = $Bios.SerialNumber.Trim()
    if (-not $serialNumber -or $serialNumber -match 'O\.E\.M|System Serial Number|Default string|^0+$'){
        $serialNumber = (Get-CimInstance Win32_ComputerSystemProduct).UUID
    }

    $device = [ordered]@{
        serial_number   = $serialNumber
        model          = $CompSys.Model
        windows_version = $DisplayVersion
        windows_edition = $OS.Caption
    }
    $outputFile = Join-Path $outputDir "$serialNumber.json"
    $device | ConvertTo-Json -Depth 10 | Set-Content -Path $outputFile -Encoding UTF8
}
catch{
    Write-Host $_ -ForegroundColor Red
}finally{
    Read-Host "Press Enter to Exit"
}