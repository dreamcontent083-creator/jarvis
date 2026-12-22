@echo off
chcp 65001 >nul
cd /d "%~dp0"
title JARVIS Installer

if exist .venv\Scripts\python.exe goto :have_venv

rem --- Компьютер дээр байгаа Python 3.9+ хувилбарыг олно (3.11-3.13 илүү тохиромжтой) ---
set "PYEXE="
for %%V in (3.11 3.12 3.13 3.10 3.9 3) do (
  if not defined PYEXE (
    py -%%V -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1 && set "PYEXE=py -%%V"
  )
)
if not defined PYEXE (
  python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1 && set "PYEXE=python"
)
if not defined PYEXE (
  python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1 && set "PYEXE=python3"
)
if not defined PYEXE (
  echo Python 3.9 эсвэл түүнээс шинэ хувилбар олдсонгүй.
  echo https://www.python.org/downloads/ -оос Python 3.11 эсвэл 3.12 суулгаад "Add Python to PATH"-г чагтална уу.
  pause
  exit /b 1
)
echo Олдсон Python: %PYEXE%
%PYEXE% --version
%PYEXE% -m venv .venv
if errorlevel 1 (
  echo .venv үүсгэж чадсангүй.
  pause
  exit /b 1
)

:have_venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Сангууд суулгахад алдаа гарлаа. Интернетээ шалгаад дахин ажиллуулна уу.
  pause
  exit /b 1
)
rem PyAudio (микрофон) зарим Python хувилбар дээр суухгүй байж болно. Тэр тохиолдолд бусад нь ажиллана.
python -m pip install PyAudio==0.2.14
if errorlevel 1 (
  echo.
  echo АНХААР: PyAudio суусангүй. Микрофоноор ярих боломжгүй, бичиж харилцах нь ажиллана.
  echo Python 3.11 эсвэл 3.12 ашиглавал PyAudio асуудалгүй суудаг.
)
echo Суулгалт дууслаа.
if not "%1"=="auto" pause
