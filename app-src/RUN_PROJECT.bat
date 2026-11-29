@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL_REQUIREMENTS.bat first & pause & exit /b 1)
if not exist signaling\node_modules\ws (echo Run INSTALL_REQUIREMENTS.bat first & pause & exit /b 1)
set "DISABLE_SQLALCHEMY_CEXT=1"
.venv\Scripts\python.exe launch.py
pause
