@echo off
cd /d "%~dp0"
echo === KlipBot kurulumu ===
winget install -e --id Python.Python.3.12 --accept-source-agreements
winget install -e --id Gyan.FFmpeg
py -3.12 -m venv .venv || goto hata
.venv\Scripts\python -m pip install -U pip "yt-dlp[default,curl-cffi]" requests pillow pywebview faster-whisper nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*" || goto hata
mkdir muzik efektler\ses efektler\video editler 2>nul
.venv\Scripts\python test.py || goto hata
echo Kurulum bitti. DERLE.bat ile KlipBot.exe olustur.
pause
exit /b 0
:hata
echo KURULUM TAMAMLANAMADI. Yukaridaki hatayi gonder. Python yeni kurulduysa pencereyi kapatip tekrar dene.
pause
exit /b 1
