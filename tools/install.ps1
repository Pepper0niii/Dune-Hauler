# One-shot install: tools -> flash MicroPython -> deploy the project.
#   tools\install.ps1                    auto-detects the port
#   tools\install.ps1 -Port COM5 -ManualBoot
param(
  [string]$Port = '',
  [string]$Project = '16-channel-servo-tester',
  [int]$Baud = 115200,
  [switch]$ManualBoot
)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
& "$here\setup.ps1"
& "$here\flash.ps1" -Port $Port -Baud $Baud -ManualBoot:$ManualBoot
Write-Host ""
Read-Host "Tap the EN (reset) button on the board once, then press Enter here to copy the app"
& "$here\deploy.ps1" -Port $Port -Project $Project
