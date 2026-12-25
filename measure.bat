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
echo 3. Whole sentences
"%PY%" tools\bench.py --say tests\market.tsv --name "2 Market sentences"
echo.
echo 4. Prices with a crowd half as loud as the shopkeeper
"%PY%" tools\bench.py --noise 6 --limit 100 --name "3 Prices, crowd half as loud"
echo.
echo 5. Whole sentences with a crowd half as loud
"%PY%" tools\bench.py --say tests\market.tsv --noise 6 --name "4 Sentences, crowd half as loud"
echo.
echo 6. The stress test: a crowd exactly as loud as the shopkeeper
"%PY%" tools\bench.py --say tests\market.tsv --noise 0 --name "5 Sentences, crowd just as loud"
if exist "recordings\" (
  echo.
  echo 7. Your recordings
  "%PY%" tools\bench.py --folder recordings --name "6 Real people"
)
echo.
echo Done. The table is in README.md and every answer is in the results folder.
pause
