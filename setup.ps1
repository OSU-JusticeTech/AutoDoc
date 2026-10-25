param(
    [switch]$Demo
)

$ErrorActionPreference = "Stop"

function Invoke-NativeCommand {
    param(
        [string]$FilePath,
        [string[]]$Arguments
    )

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: $FilePath $($Arguments -join ' ')"
    }
}

$nodeCommand = Get-Command -Name "node" -CommandType Application | Select-Object -First 1
$nodePath = $nodeCommand.Source
$nodeVersionText = ([string](& $nodePath "--version")).Trim() -replace "^v", ""
if ($LASTEXITCODE -ne 0) {
    throw "Unable to determine the Node.js version."
}

try {
    $nodeVersion = [version]$nodeVersionText
}
catch {
    throw "Unable to parse the Node.js version: $nodeVersionText"
}

if ($nodeVersion -lt [version]"22.12.0") {
    throw "Node.js 22.12.0 or later is required. Found $nodeVersionText."
}

$npmCommand = Get-Command -Name "npm" | Select-Object -First 1
$npmCli = Join-Path (Split-Path -Path $npmCommand.Source -Parent) "node_modules\npm\bin\npm-cli.js"
if (-not (Test-Path -LiteralPath $npmCli -PathType Leaf)) {
    throw "npm was not found at $npmCli"
}

$env:AUTODOC_NODE_EXECUTABLE = $nodePath
$env:AUTODOC_NPM_CLI = $npmCli

$root = $PSScriptRoot

Invoke-NativeCommand -FilePath "python" -Arguments @("-m", "pip", "install", "-r", (Join-Path $root "backend\requirements.txt"))
Invoke-NativeCommand -FilePath "python" -Arguments @("-m", "pip", "install", "-r", (Join-Path $root "database\requirements.txt"))

Push-Location (Join-Path $root "frontend")
try {
    Invoke-NativeCommand -FilePath $nodePath -Arguments @($npmCli, "ci")
}
finally {
    Pop-Location
}

Push-Location (Join-Path $root "database")
try {
    Invoke-NativeCommand -FilePath "python" -Arguments @("-m", "alembic", "-c", "alembic.ini", "upgrade", "head")
    Invoke-NativeCommand -FilePath "python" -Arguments @("seed.py")
    if ($Demo) {
        Invoke-NativeCommand -FilePath "python" -Arguments @("seed_demo.py")
    }
}
finally {
    Pop-Location
}
