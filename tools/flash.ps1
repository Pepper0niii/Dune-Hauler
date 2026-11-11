# Flashes MicroPython onto the ESP32 (this erases everything on it first).
#   tools\flash.ps1                    auto-detects the port
#   tools\flash.ps1 -Port COM5         pick the port yourself
#   tools\flash.ps1 -Baud 460800       faster (default 115200 is slow but works with poor cables / USB hubs)
#   tools\flash.ps1 -ManualBoot        for boards without auto-reset: you hold BOOT yourself (see docs\GETTING-STARTED.md)
param(
  [string]$Port = '',
  [string]$Version = '20260824-v1.29.0',
  [int]$Baud = 115200,
  [switch]$SkipErase,
  [switch]$ManualBoot
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\_common.ps1"
$root = Get-RepoRoot
$esptool = Get-VenvTool 'esptool.exe'
$Port = Find-EspPort $Port
Assert-PortFree $Port
$fw = Join-Path $root "firmware\ESP32_GENERIC-$Version.bin"
if (-not (Test-Path $fw)) {
  New-Item -ItemType Directory -Force (Split-Path $fw) | Out-Null
  $url = "https://micropython.org/resources/firmware/ESP32_GENERIC-$Version.bin"
  Write-Host "Downloading MicroPython $Version ..."
  Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $fw
}
$before = if ($ManualBoot) { @('--before', 'no-reset') } else { @() }
if ($ManualBoot) {
  Write-Host ""
  Write-Host "MANUAL BOOT: hold the BOOT button, tap EN (reset) once, keep holding BOOT until you see 'Writing at ...', then let go." -ForegroundColor Yellow
  Write-Host "Starting in 5 seconds..."
  Start-Sleep -Seconds 5
} else {
  Write-Host "If it sits on 'Connecting......' hold the BOOT button on the board until it moves on."
}
if (-not $SkipErase) {
  & $esptool --port $Port @before erase-flash
  if ($LASTEXITCODE -ne 0) { throw "ERASE FAILED: the board did not answer. Try: a different DATA cable straight into the PC; hold the BOOT button while it says 'Connecting...'; or run again with  -ManualBoot . See docs\TROUBLESHOOTING.md." }
}
& $esptool --port $Port --baud $Baud @before write-flash 0x1000 $fw
if ($LASTEXITCODE -ne 0) { throw "Flashing failed. Try a shorter data cable straight into the PC, keep -Baud 115200, or use -ManualBoot. See docs\TROUBLESHOOTING.md." }
Write-Host ""
Write-Host "MicroPython flashed. Tap the EN (reset) button once, then run  tools\deploy.ps1" -ForegroundColor Green
