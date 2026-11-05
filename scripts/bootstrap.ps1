$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$env:UV_CACHE_DIR = Join-Path $projectRoot '.cache\uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $projectRoot '.python'
uv python install 3.12.12 --no-bin --no-registry
if ($LASTEXITCODE -ne 0) { throw 'Python installation failed.' }
uv sync --locked
if ($LASTEXITCODE -ne 0) { throw 'Environment synchronization failed.' }
