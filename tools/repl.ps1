param([string]$Port = 'COM5')
$root = Split-Path -Parent $PSScriptRoot
& (Join-Path $root '.venv\Scripts\mpremote.exe') connect $Port repl
