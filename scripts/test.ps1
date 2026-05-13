$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot/..
uv run pytest --cov-report=term-missing
