param([string]$Port = 'COM5')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$mp = Join-Path $root '.venv\Scripts\mpremote.exe'
Get-ChildItem (Join-Path $root 'src') -File | ForEach-Object {
  & $mp connect $Port fs cp $_.FullName ":$($_.Name)"
}
& $mp connect $Port reset
