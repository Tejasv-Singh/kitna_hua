@echo off
setlocal
cd /d "%~dp0"
title Kitna Hua?

if exist ".venv\ready.txt" goto key

set "PY="
for %%P in ("py -3" "python") do if not defined PY (
  %%~P -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul && set "PY=%%~P"
)
if not defined PY (
  echo Python 3.10 or newer is needed. Get it from https://www.python.org/downloads/
  pause
  exit /b 1
)
echo Setting up. This happens once and takes a minute.
%PY% -m venv .venv || goto failed
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements-dev.txt || goto failed
echo ok> ".venv\ready.txt"

:key
if not exist ".env" copy /y ".env.example" ".env" >nul
findstr /r /c:"^SARVAM_API_KEY=..*" ".env" >nul && goto start
".venv\Scripts\python.exe" tools\setup.py

:start
echo.
echo Kitna Hua? is running at http://localhost:8000
echo Keep this window open. Press Ctrl+C to stop.
echo.
start "" http://localhost:8000
".venv\Scripts\python.exe" -m uvicorn main:app --port 8000
pause
exit /b

:failed
echo.
echo Setup did not finish. The message above says why. Fix it and run this file again.
pause
exit /b 1
