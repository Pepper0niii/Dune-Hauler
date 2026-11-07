# Copies a project's src\ folder onto the ESP32 (code, web page and add-ons), then restarts it.
# Run it again any time you change something. Your saved settings/profiles on the board are kept.
#   tools\deploy.ps1                 auto-detects the port
#   tools\deploy.ps1 -Port COM5
param(
  [string]$Port = '',
  [string]$Project = '16-channel-servo-tester'
)
$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\_common.ps1"
$root = Get-RepoRoot
$mp = Get-VenvTool 'mpremote.exe'
$src = Join-Path $root "$Project\src"
if (-not (Test-Path $src)) { throw "Project '$Project' not found" }
$Port = Find-EspPort $Port
Write-Host "Deploying $Project to $Port ..."
& $mp connect $Port fs mkdir :www 2>$null
& $mp connect $Port fs mkdir :data 2>$null
# every sub-folder under src (e.g. www/addons/clamp), parents first
Get-ChildItem $src -Recurse -Directory | Where-Object { $_.FullName -notmatch '__pycache__' } | Sort-Object { $_.FullName.Length } | ForEach-Object {
  $rd = $_.FullName.Substring($src.Length + 1).Replace('\', '/')
  & $mp connect $Port fs mkdir ":$rd" 2>$null
}
$failed = 0
Get-ChildItem $src -Recurse -File | Where-Object { $_.Name -ne 'main.py' -and $_.FullName -notmatch '__pycache__' -and $_.Extension -ne '.pyc' } | ForEach-Object {
  $rel = $_.FullName.Substring($src.Length + 1).Replace('\', '/')
  Write-Host "  $rel"
  & $mp connect $Port fs cp $_.FullName ":$rel"
  if ($LASTEXITCODE -ne 0) { $failed++ }
}
& $mp connect $Port fs cp (Join-Path $src 'main.py') ':main.py'
if ($LASTEXITCODE -ne 0) { $failed++ }
if ($failed -gt 0) {
  throw "$failed file(s) failed to copy. Is the board running MicroPython (did you flash it)? Is another program (Thonny, a serial monitor) using the port? See docs\TROUBLESHOOTING.md."
}
& $mp connect $Port reset
Write-Host ""
Write-Host "Done. On your phone join the Wi-Fi named after the project (default password: servotester), then open http://192.168.4.1/" -ForegroundColor Green
