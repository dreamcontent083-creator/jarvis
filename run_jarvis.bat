@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "JARVIS_HIDDEN="
if /i "%~1"=="hidden" set "JARVIS_HIDDEN=--hidden"
if not exist .venv\Scripts\python.exe (
  echo Анх удаа ажиллаж байна. Сангуудыг суулгаж байна...
  call install.bat auto
)
if not exist .venv\Scripts\python.exe (
  echo Суулгалт амжилтгүй боллоо.
  if not defined JARVIS_HIDDEN pause
  exit /b 1
)
call .venv\Scripts\activate
rem requirements.txt өөрчлөгдсөн (шинэчлэлт) эсвэл сан дутуу бол суулгана
python -c "import hashlib,sys;h=hashlib.md5(open('requirements.txt','rb').read()).hexdigest();s=open('.venv/req.stamp').read().strip() if __import__('os').path.exists('.venv/req.stamp') else '';sys.exit(0 if h==s else 1)"
if errorlevel 1 goto install_req
python -c "import speech_recognition, pyttsx3, edge_tts, docx, openpyxl, pypdf, pystray, PIL" 2>nul
if errorlevel 1 goto install_req
goto run
:install_req
echo Сангуудыг шалгаж суулгаж байна...
python -m pip install -r requirements.txt
if not errorlevel 1 python -c "import hashlib;open('.venv/req.stamp','w').write(hashlib.md5(open('requirements.txt','rb').read()).hexdigest())"
:run
rem Шинэчлэлтийн дараа өмнөх асалт унасан бол хуучин хувилбарыг сэргээнэ
python jarvis_update.py --guard
python main.py %JARVIS_HIDDEN%
if errorlevel 1 (
  python jarvis_update.py --guard
  if errorlevel 3 (
    echo Хуучин хувилбараар дахин асааж байна...
    python main.py %JARVIS_HIDDEN%
  )
)
if not defined JARVIS_HIDDEN if errorlevel 1 pause
