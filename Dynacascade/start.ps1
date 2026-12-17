param([switch]$Receiver, [switch]$Test)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create venv. Install Python 3.10+." }
}
& $py -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency install failed." }
if ($Test) { & $py -m pytest -q }
elseif ($Receiver) { & $py scripts\receiver.py }
else { & $py -m streamlit run app.py --server.address 127.0.0.1 }
