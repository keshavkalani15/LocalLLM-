$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $projectPython)) {
    python -c "import sys; assert (3,12) <= sys.version_info[:2] < (3,14), 'Python 3.12 or 3.13 is required.'"
    if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.12 or 3.13 first.' }
    python -m venv '.venv'
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the virtual environment.' }
}
& $projectPython -m pip install -r 'requirements.lock.txt'
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }
& $projectPython -m pip install --no-deps -e .
if ($LASTEXITCODE -ne 0) { throw 'Application package installation failed.' }
Push-Location -LiteralPath (Join-Path $PSScriptRoot 'frontend')
try {
    npm.cmd ci --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
} finally { Pop-Location }
Write-Output 'Setup complete. Run start.ps1. Ollama and a local model must also be installed.'
