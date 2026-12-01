@echo off
title Smart Kitchen Telegram Bot - Arnav MCA Minor Project
color 0A
echo ============================================================
echo   Smart Kitchen Shopping List Telegram Bot
echo   Bot Username: @CoolKitchenBot
echo ============================================================
echo.
echo Stopping any existing bot instances to prevent conflict...
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.CommandLine -like '*run_bot.py*' -or $_.CommandLine -like '*bot.py*') -and $_.ProcessId -ne $PID } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
timeout /t 1 /nobreak >nul
echo.
echo Starting bot in polling mode...
echo (Press Ctrl+C to stop)
echo.
python run_bot.py
pause
