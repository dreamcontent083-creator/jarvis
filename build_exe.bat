@echo off
chcp 65001 >nul
call .venv\Scripts\activate
pyinstaller --noconfirm --clean --onefile --windowed --name JARVIS ^
  --add-data "blender;blender" ^
  --add-data "sketchup;sketchup" ^
  --add-data "web;web" ^
  --hidden-import win32timezone --hidden-import pystray._win32 ^
  main.py
echo.
echo EXE: dist\JARVIS.exe
pause
