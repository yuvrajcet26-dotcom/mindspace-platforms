@echo off
title MINDSPACE - Stop Servers
echo Stopping MindSpace processes on ports 8000 and 5173...
powershell -NoProfile -Command "foreach ($p in 8000,5173) { Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object { if ($_ -gt 0) { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue; Write-Host \"Stopped PID $_ on port $p\" } } }"
echo Done.
timeout /t 3 >nul
exit /b 0
