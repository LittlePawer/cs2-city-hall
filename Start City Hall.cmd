@echo off
setlocal
cd /d "%~dp0"
echo.
echo   CS2 City Hall   /   AIRI Mayor
echo.
echo   [1]  Watch the offline council demo
echo   [2]  Check the local model
echo   [3]  Run the mayor in AIRI-Council
echo   [4]  Stop the mayor
echo   [5]  Open the setup guide
echo   [Q]  Quit
echo.
choice /c 12345Q /n /m "Select 1-5 or Q: "
if errorlevel 6 exit /b
if errorlevel 5 goto guide
if errorlevel 4 goto stop
if errorlevel 3 goto play
if errorlevel 2 goto check
start "" "%~dp0demo.html"
exit /b
:guide
start "" notepad.exe "%~dp0docs\play.md"
exit /b
:stop
python -X utf8 cityhall.py stop
goto done
:check
python -X utf8 menu.py check
goto done
:play
python -X utf8 menu.py play
:done
pause
