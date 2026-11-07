param(
  [string]$Port = 'COM5',
  [string]$Project = '16-channel-servo-tester'
)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$mp = Join-Path $root '.venv\Scripts\mpremote.exe'
$src = Join-Path $root "$Project\src"
if (-not (Test-Path $src)) { throw "Project '$Project' not found" }
Write-Host "Deploying $Project to $Port ..."
& $mp connect $Port fs mkdir :www 2>$null
& $mp connect $Port fs mkdir :data 2>$null
# every sub-folder under src (e.g. www/addons/clamp), parents first
Get-ChildItem $src -Recurse -Directory | Where-Object { $_.FullName -notmatch '__pycache__' } | Sort-Object { $_.FullName.Length } | ForEach-Object {
  $rd = $_.FullName.Substring($src.Length + 1).Replace('\', '/')
  & $mp connect $Port fs mkdir ":$rd" 2>$null
}
Get-ChildItem $src -Recurse -File | Where-Object { $_.Name -ne 'main.py' -and $_.FullName -notmatch '__pycache__' -and $_.Extension -ne '.pyc' } | ForEach-Object {
  $rel = $_.FullName.Substring($src.Length + 1).Replace('\', '/')
  Write-Host "  $rel"
  & $mp connect $Port fs cp $_.FullName ":$rel"
}
& $mp connect $Port fs cp (Join-Path $src 'main.py') ':main.py'
& $mp connect $Port reset
Write-Host "Done. Connect your phone to the Wi-Fi network named after the project."
