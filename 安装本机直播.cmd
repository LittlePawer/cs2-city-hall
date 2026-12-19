@echo off
setlocal
set "DEST=%LOCALAPPDATA%\CS2-CityHall\video-env"
where py.exe >nul 2>nul
if errorlevel 1 goto fallback
py -3.12 -m venv "%DEST%" && goto packages
:fallback
python -c "import sys;assert sys.version_info[:2]==(3,12)" || goto failed
python -m venv "%DEST%" || goto failed
:packages
"%DEST%\Scripts\python.exe" -I -m pip install --no-deps --only-binary=:all: "numpy==2.3.5" "windows-capture==2.0.1" "opencv-python-headless==5.1.0.95" "av==19.1.0" || goto failed
"%DEST%\Scripts\python.exe" -I -c "import numpy,cv2,av,windows_capture" || goto failed
echo Ready. Open City Hall and select Live or Split.
pause
exit /b 0
:failed
echo Install 64-bit Python 3.12 and check your internet connection, then retry.
pause
exit /b 1
