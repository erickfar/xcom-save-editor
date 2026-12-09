@echo off
setlocal
cd /d "%~dp0"
if exist "tools\venv\Scripts\python.exe" (
  "tools\venv\Scripts\python.exe" build_exe.py %*
) else (
  python build_exe.py %*
)
endlocal
