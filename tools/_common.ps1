# Shared helpers for the tools\*.ps1 scripts (dot-sourced; not meant to be run directly).

function Get-RepoRoot { Split-Path -Parent $PSScriptRoot }

function Get-VenvTool([string]$name) {
  $p = Join-Path (Get-RepoRoot) ".venv\Scripts\$name"
  if (-not (Test-Path $p)) { throw "Missing $p - run  tools\setup.ps1  first (or just run  tools\start.ps1 )." }
  return $p
}

$script:DriverHelp = @"
  - CP210x chip (Silicon Labs): https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers
  - CH340 / CH9102 chip (WCH):  https://www.wch-ic.com/downloads/CH341SER_EXE.html
"@

# USB devices Windows sees but has no working driver for (yellow "!" in Device Manager).
function Get-DriverlessUsb {
  try {
    @(Get-CimInstance Win32_PnPEntity -ErrorAction Stop | Where-Object {
      $_.ConfigManagerErrorCode -ne 0 -and ($_.PNPDeviceID -match '^USB' -or $_.Name -match 'CP210|CH340|CH341|CH9102|UART|Serial')
    })
  } catch { @() }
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
    Write-Host "Board found on $($Matches[1])  ($($hits[0].Name))"
    return $Matches[1]
  }
  if ($hits.Count -gt 1) {
    Write-Host "More than one USB-serial device is plugged in:" -ForegroundColor Yellow
    $hits | ForEach-Object { Write-Host "   $($_.Name)" }
    throw "Unplug the ones you do not need, or run again and say which one, for example:  -Port COM5"
  }
  $nodrv = Get-DriverlessUsb
  if ($nodrv.Count -gt 0) {
    Write-Host "Windows sees a USB device but has no driver for it:" -ForegroundColor Yellow
    $nodrv | ForEach-Object { Write-Host "   $($_.Name)" }
    throw @"
DRIVER NOT FOUND: install the USB driver for your board's USB chip, then unplug and replug the board:
$script:DriverHelp
"@
  }
  throw @"
BOARD NOT FOUND: no ESP32 USB port is visible. Check that:
  - the board is plugged in with a DATA USB cable (many cables only charge - try another cable),
  - it is plugged straight into the computer (not a hub or monitor),
  - the USB driver is installed if Windows shows no COM port at all:
$script:DriverHelp  - then run  tools\ports.ps1  to see what Windows sees, and pass the port yourself:  -Port COM5
"@
}

# Throws a clear message when another program (Thonny, Arduino IDE, a serial monitor) holds the port.
function Assert-PortFree([string]$Port) {
  $sp = New-Object System.IO.Ports.SerialPort $Port
  try { $sp.Open(); $sp.Close() }
  catch [System.UnauthorizedAccessException] {
    throw "PORT BUSY: $Port is in use by another program. Close Thonny, the Arduino IDE, PuTTY or any serial monitor, then run this again."
  }
  catch [System.IO.IOException] {
    throw "BOARD NOT RESPONDING on $Port (it disappeared or the cable is loose). Replug the board and run this again."
  }
  catch { }
  finally { $sp.Dispose() }
}
