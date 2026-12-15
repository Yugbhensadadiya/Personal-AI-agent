@echo off
cd /d "%~dp0JarvisRuntime"
start "" "env\Scripts\pythonw.exe" "%~dp0JarvisRuntime\web_server.py" --open
