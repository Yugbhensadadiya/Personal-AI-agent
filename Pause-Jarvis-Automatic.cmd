@echo off
powershell.exe -NoProfile -Command "Get-ScheduledTask -TaskName 'Aura Jarvis Morning','Aura Jarvis Login' | Disable-ScheduledTask | Select-Object TaskName,State"
pause
