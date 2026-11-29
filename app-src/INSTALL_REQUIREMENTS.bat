@echo off
setlocal
cd /d "%~dp0"
py -3.14 --version >nul 2>&1
if not errorlevel 1 (set "PY=py -3.14") else (set "PY=py")
if not exist .venv\Scripts\python.exe (
  %PY% -m venv .venv || (echo Python not found & pause & exit /b 1)
)
.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel || (pause & exit /b 1)
set "DISABLE_SQLALCHEMY_CEXT=1"
.venv\Scripts\python.exe -m pip install -r requirements.txt || (pause & exit /b 1)
echo [CN] Installing pure Python SQLAlchemy for managed Windows devices...
.venv\Scripts\python.exe -m pip uninstall -y sqlalchemy || (pause & exit /b 1)
.venv\Scripts\python.exe -m pip install --no-binary=sqlalchemy --no-cache-dir --no-build-isolation "SQLAlchemy>=2.0,<3" || (pause & exit /b 1)
.venv\Scripts\python.exe -c "import sqlalchemy; print('SQLAlchemy OK',sqlalchemy.__version__)" || (pause & exit /b 1)
where npm >nul 2>&1 || (echo Install Node.js LTS then reopen CMD & pause & exit /b 1)
call npm --prefix signaling install || (pause & exit /b 1)
.venv\Scripts\python.exe configure_env.py
.venv\Scripts\python.exe -m unittest discover -s tests -v
call npm --prefix signaling test
pause
