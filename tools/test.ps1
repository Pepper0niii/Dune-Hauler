# Runs the automated tests (needs  tools\setup.ps1 -Dev  once).
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root '.venv\Scripts\python.exe'
$dev = Join-Path $root '16-channel-servo-tester\dev'
$bad = 0
foreach ($t in 'test_limits.py', 'selftest.py', 'test_addons.py', 'test_profiles.py', 'test_led.py', 'test_hub.py', 'test_calib.py', 'test_security.py', 'test_pad.py', 'test_web31.py', 'test_assign.py', 'test_coupler.py', 'test_rec.py') {
  Write-Host "=== $t ==="
  & $py -u (Join-Path $dev $t)
  if ($LASTEXITCODE -ne 0) { $bad++ }
}
if ($bad) { Write-Host "$bad test file(s) FAILED" -ForegroundColor Red; exit 1 }
Write-Host "All tests passed" -ForegroundColor Green
