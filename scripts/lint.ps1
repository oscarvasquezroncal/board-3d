$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot/..
uv run ruff check .
