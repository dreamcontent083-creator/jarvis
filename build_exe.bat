@echo off
chcp 65001 >nul
call .venv\Scripts\activate
rem Claude AI (optional)
python -m pip install "anthropic>=2.25,<3"
pyinstaller --noconfirm --clean --onefile --windowed --name JARVIS ^
  --add-data "blender;blender" ^
  --add-data "sketchup;sketchup" ^
  --add-data "web;web" ^
  --hidden-import anthropic --hidden-import win32timezone --hidden-import pystray._win32 ^
  main.py
echo.
echo EXE: dist\JARVIS.exe
pause
