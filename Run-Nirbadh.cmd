@echo off
setlocal
title Nirbadh - Mumbai dashboard
cd /d "%~dp0"
".venv\Scripts\python.exe" -m scripts.launch_mumbai %*
if errorlevel 1 pause
