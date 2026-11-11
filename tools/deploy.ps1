# Copies a project's src\ folder onto the ESP32 (code, web page and add-ons), then restarts it.
# Run it again any time you change something. Your saved settings/profiles on the board are kept.
#   tools\deploy.ps1                 auto-detects the port
#   tools\deploy.ps1 -Port COM5
# v2: the Python modules are precompiled to .mpy (mpy-cross) before they are copied. Compiling ~100 KB of Python on
# the ESP32 itself at every boot used so much memory that the Wi-Fi / I2C / network drivers could not start
# ("WiFi Out of Memory", "no memory for i2c master bus"). main.py stays a plain .py file.
param(
  [string]$Port = '',
  [string]$Project = '16-channel-servo-tester'
)
$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\_common.ps1"
$root = Get-RepoRoot
$mp = Get-VenvTool 'mpremote.exe'
$py = Get-VenvTool 'python.exe'
$src = Join-Path $root "$Project\src"
if (-not (Test-Path $src)) { throw "Project '$Project' not found" }
$Port = Find-EspPort $Port
Assert-PortFree $Port

# mpremote sometimes cannot interrupt the running app on the first try ("could not enter raw repl"): try 3 times
function Invoke-Mp {
  for ($k = 1; $k -le 3; $k++) {
    & $mp connect $Port @args | Out-Host     # (Out-Host: only $true / $false is returned, not mpremote's text)
    if ($LASTEXITCODE -eq 0) { return $true }
    Start-Sleep -Seconds 2
  }
  return $false
}

# 1. precompile
$build = Join-Path $env:TEMP "$Project-mpy"
Remove-Item $build -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $build | Out-Null
& $py -c "import mpy_cross" 2>$null
if ($LASTEXITCODE -ne 0) { & $py -m pip install -q -r (Join-Path $root 'requirements.txt') }
$mods = Get-ChildItem $src -Filter *.py | Where-Object { $_.Name -ne 'main.py' }
foreach ($m in $mods) {
  & $py -m mpy_cross -march=xtensawin -o (Join-Path $build ($m.BaseName + '.mpy')) $m.FullName
  if ($LASTEXITCODE -ne 0) { throw "COMPILE FAILED: $($m.Name) has an error (see above). Nothing was copied to the board." }
}
Write-Host "Compiled $($mods.Count) modules to .mpy"

# 2. copy
Write-Host "Deploying $Project to $Port ..."
$failed = 0
$dirs = @(':www', ':data') + (Get-ChildItem $src -Recurse -Directory | Where-Object { $_.FullName -notmatch '__pycache__' } |
  Sort-Object { $_.FullName.Length } | ForEach-Object { ':' + $_.FullName.Substring($src.Length + 1).Replace('\', '/') })
foreach ($d in $dirs) { & $mp connect $Port fs mkdir $d 2>$null | Out-Null }
foreach ($m in $mods) {
  Write-Host "  $($m.BaseName).mpy"
  if (-not (Invoke-Mp fs cp (Join-Path $build ($m.BaseName + '.mpy')) (':' + $m.BaseName + '.mpy'))) { $failed++ }
  & $mp connect $Port fs rm (':' + $m.Name) 2>$null | Out-Null    # an old .py would be imported instead of the .mpy
}
Get-ChildItem $src -Recurse -File | Where-Object { $_.Extension -ne '.py' -and $_.Extension -ne '.pyc' -and $_.FullName -notmatch '__pycache__' } | ForEach-Object {
  $rel = $_.FullName.Substring($src.Length + 1).Replace('\', '/')
  Write-Host "  $rel"
  if (-not (Invoke-Mp fs cp $_.FullName ":$rel")) { $failed++ }
}
if (-not (Invoke-Mp fs cp (Join-Path $src 'main.py') ':main.py')) { $failed++ }
if ($failed -gt 0) {
  throw "COPY FAILED: $failed file(s) did not reach the board. Either MicroPython is not on it yet (run  tools\start.ps1 -Flash  for a brand-new board), another program (Thonny, a serial monitor) grabbed the port, or the cable is loose. See docs\TROUBLESHOOTING.md."
}
& $mp connect $Port fs rm :data/crash.json 2>$null | Out-Null     # a fresh deploy starts with a clean crash counter
& $mp connect $Port reset
Write-Host ""
Write-Host "Done. On your phone join the Wi-Fi '16 Channel Servo Tester' (password: servotester the first time, afterwards the one you chose), then open http://192.168.4.1/" -ForegroundColor Green
