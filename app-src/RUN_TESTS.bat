@echo off
cd /d "%~dp0"
set "DISABLE_SQLALCHEMY_CEXT=1"
.venv\Scripts\python.exe -m unittest discover -s tests -v
call npm --prefix signaling test
pause
