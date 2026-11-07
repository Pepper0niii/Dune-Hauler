# Opens the MicroPython console on the board (see the boot log and error messages). Leave with Ctrl-X.
param([string]$Port = '')
. "$PSScriptRoot\_common.ps1"
$Port = Find-EspPort $Port
& (Get-VenvTool 'mpremote.exe') connect $Port repl
