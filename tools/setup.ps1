# Creates .venv and installs the tools (esptool = flasher, mpremote = file copier/REPL).
# Add -Dev to also install what the simulator, tests and screenshot script need.
param([switch]$Dev)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  throw "Python 3.9+ is not installed (or not on PATH). Install it from python.org (tick 'Add python.exe to PATH') and run this again."
}
if (-not (Test-Path .venv)) { python -m venv .venv }
$py = Join-Path $root '.venv\Scripts\python.exe'
& $py -m pip install --upgrade pip
$req = if ($Dev) { 'requirements-dev.txt' } else { 'requirements.txt' }
& $py -m pip install -r $req
if ($LASTEXITCODE -ne 0) { throw "pip install failed (no internet?)" }
& (Join-Path $root '.venv\Scripts\esptool.exe') version
& (Join-Path $root '.venv\Scripts\mpremote.exe') --version
Write-Host "Setup done."
