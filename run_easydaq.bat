@echo off
:: Batch file to run EasyDAQ GUI
:: Navigate to the directory where main.py is located

cd /d "%~dp0"
echo Starting EasyDAQ GUI...
python main.py
pause
