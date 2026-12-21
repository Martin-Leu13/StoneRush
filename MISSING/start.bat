@echo off
rem Startet MISSING im Browser. Der kleine Server laeuft unsichtbar im Hintergrund
rem und beendet sich von selbst, wenn das Spiel 2 Stunden lang zu ist.
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
  start "" pythonw server.py
) else (
  start "" pyw server.py
)
