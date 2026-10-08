# start.ps1

$root = $PSScriptRoot

# Frontend
Start-Process powershell -ArgumentList "-NoExit", "-Command", "
    Set-Location '$root\frontend';
    npm install;
    npm run dev
"

# Backend
Start-Process powershell -ArgumentList "-NoExit", "-Command", "
    Set-Location '$root\backend';
    `$env:AUTODOC_DEV_MODE = 'true';
    pip install -r requirements.txt;
    python -m uvicorn app.main:app --reload
"

# Docassemble
Start-Process powershell -ArgumentList "-NoExit", "-Command", "
    Set-Location '$root';
    docker compose -f docassemble-compose.yml up -d
" 