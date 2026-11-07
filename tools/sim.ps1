# Runs the web app on your PC with a simulated PCA9685 - no hardware needed.  Open http://localhost:8080
#   tools\sim.ps1 [-Port 8080]
param([int]$Port = 8080)
$root = Split-Path -Parent $PSScriptRoot
& (Join-Path $root '.venv\Scripts\python.exe') (Join-Path $root '16-channel-servo-tester\dev\sim.py') $Port
