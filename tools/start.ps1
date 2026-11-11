# ONE command to get the 16 Channel Servo Tester onto an ESP32 and ready for your phone.
# It installs the tools if needed, finds the board, flashes MicroPython only if the board does not have it yet,
# copies the app, checks it on the board and tells you what to do next. Safe to run again at any time:
# your saved settings, limits and profiles on the board are kept.
#
#   powershell -ExecutionPolicy Bypass -File tools\start.ps1
#   powershell -ExecutionPolicy Bypass -File tools\start.ps1 -Port COM5          (if several boards are plugged in)
#   powershell -ExecutionPolicy Bypass -File tools\start.ps1 -ManualBoot         (board without auto-reset)
#   powershell -ExecutionPolicy Bypass -File tools\start.ps1 -Flash              (brand-new board: install MicroPython;
#                                                                                  this ERASES the board, so it is never automatic)
param(
  [string]$Port = '',
  [switch]$ManualBoot,
  [switch]$Flash
)
$ErrorActionPreference = 'Continue'     # native tools write progress to stderr; failures are checked explicitly
$here = $PSScriptRoot
. "$here\_common.ps1"
$root = Get-RepoRoot

function Step([string]$t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }

try {
  Step "1/5  Tools"
  if (-not (Test-Path (Join-Path $root '.venv\Scripts\mpremote.exe'))) {
    Write-Host "First run: installing the tools (needs internet, about a minute)..."
    & "$here\setup.ps1"
  } else { Write-Host "Tools already installed." }
  $mp = Get-VenvTool 'mpremote.exe'

  Step "2/5  Finding the board"
  $Port = Find-EspPort $Port
  Assert-PortFree $Port

  Step "3/5  MicroPython on the board"
  # A board that is running the app does not always answer the first time (the app has to be interrupted, and after a
  # reset the REPL needs a few seconds), so ask up to 4 times. The board is only ERASED and flashed when asked with -Flash:
  # a board that simply did not answer must never lose its settings.
  $impl = ''
  if (-not $Flash) {
    for ($k = 1; $k -le 4 -and $impl -notmatch 'micropython'; $k++) {
      $impl = (& $mp connect $Port exec "import sys;print(sys.implementation.name)" 2>&1 | Out-String)
      if ($impl -notmatch 'micropython') { Write-Host "  board busy, asking again ($k/4)..."; Start-Sleep -Seconds 3 }
    }
  }
  if ($impl -match 'micropython') {
    Write-Host "MicroPython is already on the board - no flashing needed."
  } elseif (-not $Flash) {
    throw ("The board on $Port did not answer as MicroPython. Press the EN (reset) button once and run this again. " +
           "If this is a BRAND-NEW board (never set up), run it with  -Flash  to install MicroPython (that erases the board).")
  } else {
    Write-Host "MicroPython not found on the board: flashing it now (this erases the board, takes about 2 minutes)."
    & "$here\flash.ps1" -Port $Port -ManualBoot:$ManualBoot
    Write-Host "Waiting for the board to restart..."
    Start-Sleep -Seconds 4
    $impl = (& $mp connect $Port exec "import sys;print(sys.implementation.name)" 2>&1 | Out-String)
    if ($impl -notmatch 'micropython') {
      throw "The board does not answer after flashing. Press the EN (reset) button on the board once and run this command again."
    }
  }

  Step "4/5  Copying the app to the board"
  & "$here\deploy.ps1" -Port $Port
  Start-Sleep -Seconds 3

  Step "5/5  Checking the app on the board"
  $chk = (& $mp connect $Port run (Join-Path $root '16-channel-servo-tester\dev\board_check.py') 2>&1 | Out-String)
  Write-Host $chk
  & $mp connect $Port reset 2>&1 | Out-Null
  if ($chk -notmatch 'RESULT\s*:\s*OK') {
    throw "The board check did not pass (see the lines above). Run this command again; if it repeats, see docs\TROUBLESHOOTING.md."
  }

  Write-Host ""
  Write-Host "=================================================================" -ForegroundColor Green
  Write-Host "  READY. On your phone:" -ForegroundColor Green
  Write-Host ""
  Write-Host "  Wi-Fi name : 16 Channel Servo Tester"
  Write-Host "  Password   : servotester   (first time only; after setup: the one you chose)"
  Write-Host "  Address    : http://192.168.4.1/"
  Write-Host ""
  Write-Host "  Next step  : join that Wi-Fi, open the address, and choose your own"
  Write-Host "               Wi-Fi password when the page asks (10+ characters)."
  Write-Host "               Everything starts switched OFF. E-STOP is on every page."
  Write-Host "=================================================================" -ForegroundColor Green
} catch {
  Write-Host ""
  Write-Host "STOPPED: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "More help: docs\TROUBLESHOOTING.md" -ForegroundColor Yellow
  exit 1
}
