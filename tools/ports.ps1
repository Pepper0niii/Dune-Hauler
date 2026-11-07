# Lists the serial (COM) ports Windows can see, so you know which one is the ESP32.
Get-CimInstance Win32_PnPEntity | Where-Object { $_.Name -match '\(COM\d+\)' } | ForEach-Object { $_.Name }
Write-Host ""
Write-Host "The ESP32 usually shows up as 'USB-SERIAL CH340 (COMx)', 'Silicon Labs CP210x (COMx)' or 'USB Serial Device (COMx)'."
Write-Host "Unplug the board and run this again: the entry that disappears is the ESP32."
