@echo off
powershell.exe -NoProfile -Command "Get-ScheduledTask -TaskName 'Aura Jarvis Morning','Aura Jarvis Login' | Enable-ScheduledTask | Select-Object TaskName,State"
pause
