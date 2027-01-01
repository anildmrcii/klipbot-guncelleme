@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo KlipBot yapay zeka egitimi (Ragnar verisi)
echo 8 GB kart: EGIT.bat 4B    12 GB ve ustu: EGIT.bat 9B
where py >nul 2>nul || winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
if not exist .venv py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -q -U pip
python -m pip install -q torch torchvision --index-url https://download.pytorch.org/whl/cu128
python -m pip install -q transformers peft accelerate bitsandbytes pillow gguf sentencepiece
set TABAN=%1
if "%TABAN%"=="" set TABAN=4B
python egit.py veri --taban %TABAN% --klipbot .
echo.
echo Bittiyse: KlipBot ^> Zeka ^> "Egitilmis modeli yukle" ile yapay_zeka\egitilmis\model.gguf dosyasini sec.
pause
