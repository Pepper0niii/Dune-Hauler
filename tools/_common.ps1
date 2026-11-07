# Shared helpers for the tools\*.ps1 scripts (dot-sourced; not meant to be run directly).

function Get-RepoRoot { Split-Path -Parent $PSScriptRoot }

function Get-VenvTool([string]$name) {
  $p = Join-Path (Get-RepoRoot) ".venv\Scripts\$name"
  if (-not (Test-Path $p)) { throw "Missing $p - run  tools\setup.ps1  first." }
  return $p
}

# Returns the serial port to use. An explicit -Port always wins; otherwise look for a USB-serial adapter
# (CH340 / CH9102 / CP210x / FTDI) and use it if there is exactly one.
function Find-EspPort([string]$Port) {
  if ($Port) { return $Port }
  $hits = @()
  try {
    $hits = @(Get-CimInstance Win32_PnPEntity -ErrorAction Stop | Where-Object {
      $_.Name -match '\((COM\d+)\)' -and $_.Name -match 'CH340|CH341|CH9102|CP210|Silicon Labs|USB-SERIAL|USB Serial|FTDI|ESP'
    })
  } catch { }
  if ($hits.Count -eq 1) {
    $null = $hits[0].Name -match '\((COM\d+)\)'
    Write-Host "Using $($Matches[1])  ($($hits[0].Name))"
    return $Matches[1]
  }
  if ($hits.Count -gt 1) {
    Write-Host "More than one USB-serial device found:" -ForegroundColor Yellow
    $hits | ForEach-Object { Write-Host "   $($_.Name)" }
    throw "Pick one and run again with  -Port COMx"
  }
  throw @"
No ESP32 USB-serial port found. Check that:
  - the USB cable is a DATA cable (many cables only charge), plugged straight into the computer,
  - the driver is installed (most boards use a CH340 chip: search 'CH340 driver'),
  - then run  tools\ports.ps1  to see what Windows sees, and pass the port yourself:  -Port COM5
"@
}
