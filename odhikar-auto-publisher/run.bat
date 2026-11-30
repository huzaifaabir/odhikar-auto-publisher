@echo off
cd /d "%~dp0"
python -m playwright install chromium
python main.py
