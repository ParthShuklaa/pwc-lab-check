# Windows VM:  powershell -ExecutionPolicy Bypass -File .\run.ps1   (add --quick or --day 3 if needed)
Set-Location $PSScriptRoot
$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue }
if (-not $py) {
  Write-Host "[FAIL] Python 3 is not installed - this itself is a lab gap (needed on Day 3). Install Python 3.11+."
  exit 1
}
& $py.Source lab_check.py @args
