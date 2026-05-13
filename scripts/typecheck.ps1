$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot/..
uv run mypy --strict src/
