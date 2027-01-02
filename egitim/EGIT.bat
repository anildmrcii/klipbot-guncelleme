@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo KlipBot yapay zeka egitimi (Ragnar verisi). Ilerleme: egitim.log
echo 8 GB kart: EGIT.bat 4B    12 GB ve ustu: EGIT.bat 9B
set KB=%LOCALAPPDATA%\Programs\KlipBot Studio
if not exist "%KB%" set KB=.
where py >nul 2>nul || winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
if not exist .venv py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
echo kurulum basladi > egitim.log
python -m pip install -q -U pip >> egitim.log 2>&1
python -m pip install -q torch torchvision --index-url https://download.pytorch.org/whl/cu128 >> egitim.log 2>&1
python -m pip install -q transformers peft accelerate bitsandbytes pillow gguf sentencepiece >> egitim.log 2>&1
set TABAN=%1
if "%TABAN%"=="" set TABAN=4B
python -u egit.py veri --taban %TABAN% --klipbot "%KB%" %2 >> egitim.log 2>&1
echo CIKIS %ERRORLEVEL% >> egitim.log
echo Bitti. Sonuc egitim.log dosyasinda; model KlipBot'a yazildi (Zeka sayfasinda gorunur).
pause
