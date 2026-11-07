# One-shot install: environment -> flash MicroPython -> deploy the project.
param(
  [string]$Port = 'COM5',
  [string]$Project = '16-channel-servo-tester'
)
$here = $PSScriptRoot
& "$here\setup.ps1"
& "$here\flash.ps1" -Port $Port
Start-Sleep -Seconds 3
& "$here\deploy.ps1" -Port $Port -Project $Project
