$ErrorActionPreference = "Stop"

$root = $PSScriptRoot

& (Join-Path $root "setup.ps1")
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Start-Process powershell -ArgumentList "-NoExit", "-Command", "
    Set-Location '$root\frontend';
    & `$env:AUTODOC_NODE_EXECUTABLE `$env:AUTODOC_NPM_CLI run dev
"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "
    Set-Location '$root\backend';
    `$env:AUTODOC_DEV_MODE = 'true';
    python -m uvicorn app.main:app --reload
"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "
    Set-Location '$root';
    docker compose -f docassemble-compose.yml up -d
"