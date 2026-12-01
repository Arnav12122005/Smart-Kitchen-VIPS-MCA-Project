@echo off
title Smart Kitchen Web Simulator - Arnav MCA Minor Project
color 0B
echo ============================================================
echo   Smart Kitchen Shopping List Web Simulator
echo   URL: http://127.0.0.1:5000
echo ============================================================
echo.
echo Checking for previous web server instances...
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.CommandLine -like '*run_simulator.py*' -or $_.CommandLine -like '*web_simulator.py*') -and $_.ProcessId -ne $PID } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
echo.
echo Starting web application at http://127.0.0.1:5000
echo (Press Ctrl+C to stop)
echo.
python run_simulator.py
pause

