@echo off
setlocal
cd /d "%~dp0"
title Kitna Hua? - how accurate is it
if not exist ".venv\ready.txt" (
  echo Start run.bat once first. It sets everything up.
  pause
  exit /b 1
)
set "PY=.venv\Scripts\python.exe"

echo 1. Written sentences with several numbers
"%PY%" tools\bench.py --sentences
echo.
echo 2. Prices in the app's own voices
"%PY%" tools\bench.py --name "1 Prices"
echo.
echo 3. The same with a crowd as loud as the shopkeeper
"%PY%" tools\bench.py --noise 0 --limit 100 --name "2 Prices in a loud crowd"
echo.
echo 4. Whole sentences
"%PY%" tools\bench.py --say tests\market.tsv --name "3 Market sentences"
echo.
echo 5. Whole sentences with a crowd as loud as the shopkeeper
"%PY%" tools\bench.py --say tests\market.tsv --noise 0 --name "4 Market sentences in a loud crowd"
if exist "recordings\" (
  echo.
  echo 6. Your recordings
  "%PY%" tools\bench.py --folder recordings --name "5 Real people"
)
echo.
echo Done. The table is in README.md and every answer is in the results folder.
pause
