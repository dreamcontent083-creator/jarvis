@echo off
rem JARVIS launcher. Keep this file ASCII with CRLF line endings; the logic lives in jarvis_start.pyw.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call install.bat auto
if not exist ".venv\Scripts\python.exe" goto noinstall
if /i "%~1"=="hidden" goto hidden
".venv\Scripts\python.exe" jarvis_start.pyw --visible --console
if errorlevel 1 pause
exit /b
:hidden
if exist ".venv\Scripts\pythonw.exe" start "" ".venv\Scripts\pythonw.exe" jarvis_start.pyw
if not exist ".venv\Scripts\pythonw.exe" ".venv\Scripts\python.exe" jarvis_start.pyw
exit /b
:noinstall
echo JARVIS install failed. Run install.bat and check the messages.
if /i not "%~1"=="hidden" pause
exit /b 1
