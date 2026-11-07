param(
  [string]$Port = 'COM5',
  [string]$Version = '20260824-v1.29.0',
  [switch]$SkipErase
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$esptool = Join-Path $root '.venv\Scripts\esptool.exe'
$fw = Join-Path $root "firmware\ESP32_GENERIC-$Version.bin"
if (-not (Test-Path $fw)) {
  New-Item -ItemType Directory -Force (Split-Path $fw) | Out-Null
  Invoke-WebRequest -UseBasicParsing -Uri "https://micropython.org/resources/firmware/ESP32_GENERIC-$Version.bin" -OutFile $fw
}
if (-not $SkipErase) { & $esptool --port $Port erase-flash }
& $esptool --port $Port --baud 460800 write-flash 0x1000 $fw
