@echo off
chcp 65001 >nul
echo ========================================================
echo   🚀 KIBERXAVFSIZLIK KUNLIK DARSNI TOPSHIRISH VA PUSH
echo ========================================================
cd /d "%~dp0"
set "PY=python"
if exist "C:\Python314\python.exe" set "PY=C:\Python314\python.exe"
"%PY%" tracker\discipline_bot.py --done --auto-push
echo.
pause
