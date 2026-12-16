@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe (
  uv venv --python 3.12 .venv || exit /b 1
  uv pip install --python .venv\Scripts\python.exe -e .[voix] || exit /b 1
)
start "" .venv\Scripts\pythonw.exe -m tenjin
