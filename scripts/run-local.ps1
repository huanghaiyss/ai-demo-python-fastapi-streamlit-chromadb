$ErrorActionPreference = "Stop"
$projectDir = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectDir

if (-not (Test-Path -LiteralPath ".venv\Scripts\python.exe")) {
    uv venv --python 3.11
    uv sync --extra dev
}

Write-Host "请在另一个 PowerShell 窗口运行："
Write-Host ".venv\Scripts\python.exe -m streamlit run streamlit_app.py"
& ".venv\Scripts\python.exe" -m uvicorn app.main:app --reload --port 8000

