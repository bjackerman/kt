# Enable OpenSSH Server on Windows 11 - Confirmation Script
Write-Host "Checking OpenSSH Server status..." -ForegroundColor Yellow

# Check if installed
$sshServer = Get-WindowsCapability -Online | Where-Object Name -like 'OpenSSH.Server*'
if ($sshServer.State -eq 'Installed') {
    Write-Host "OpenSSH Server already installed." -ForegroundColor Green
} else {
    $confirm = Read-Host "OpenSSH Server not found. Install? (Y/N)"
    if ($confirm -eq 'Y' -or $confirm -eq 'y') {
        Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
        Write-Host "Installed OpenSSH Server." -ForegroundColor Green
    } else {
        Write-Host "Aborted." -ForegroundColor Red; exit
    }
}

# Start service
$service = Get-Service sshd -ErrorAction SilentlyContinue
if ($service.Status -eq 'Running') {
    Write-Host "sshd service already running." -ForegroundColor Green
} else {
    $confirm = Read-Host "Start sshd service and set to Automatic? (Y/N)"
    if ($confirm -eq 'Y' -or $confirm -eq 'y') {
        Start-Service sshd
        Set-Service -Name sshd -StartupType 'Automatic'
        Write-Host "sshd started and set to auto-start." -ForegroundColor Green
    } else {
        Write-Host "Aborted." -ForegroundColor Red; exit
    }
}

# Firewall rule
$fwRule = Get-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -ErrorAction SilentlyContinue
if ($fwRule) {
    Write-Host "Firewall rule already exists." -ForegroundColor Green
} else {
    $confirm = Read-Host "Add firewall rule for port 22? (Y/N)"
    if ($confirm -eq 'Y' -or $confirm -eq 'y') {
        New-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -DisplayName 'OpenSSH Server (sshd)' -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22
        Write-Host "Firewall rule added." -ForegroundColor Green
    } else {
        Write-Host "Firewall skipped - manually allow port 22 if needed." -ForegroundColor Yellow
    }
}

# Final verification
Write-Host "`nStatus check:" -ForegroundColor Cyan
Get-Service sshd
Test-NetConnection localhost -Port 22
Write-Host "`nSSH ready! Connect via: ssh username@your-ip from Termius." -ForegroundColor Green
