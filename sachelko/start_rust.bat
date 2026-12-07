@echo off
cd /d "%~dp0"
:loop
echo [%date% %time%] Starting Sachelko Rust Hub on port 8085...
py app.py
echo [%date% %time%] Server stopped! Restarting in 2 seconds...
timeout /t 2 /nobreak >nul
goto loop
