@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Once KUR.bat dosyasini calistir. & pause & exit /b 1)
echo === KlipBot derleniyor (birkac dakika) ===
.venv\Scripts\python -m pip install -U pyinstaller pywebview pillow || goto hata
.venv\Scripts\python -m PyInstaller --noconfirm --onedir --noconsole --name KlipBot --icon "%~dp0klipbot.ico" --distpath calisma\dist --workpath calisma\derleme --specpath calisma\derleme --collect-all faster_whisper --collect-all ctranslate2 --collect-all onnxruntime --collect-all curl_cffi --collect-all webview baslat.py || goto hata

if not exist calisma\paket\cuda mkdir calisma\paket\cuda
set FF=
for /f "delims=" %%F in ('where ffmpeg') do if not defined FF set "FF=%%F"
if not defined FF (echo FFmpeg bulunamadi. & goto hata)
copy /y "%FF%" calisma\paket\ffmpeg.exe >nul || goto hata
for /r ".venv\Lib\site-packages\nvidia" %%F in (*.dll) do copy /y "%%F" calisma\paket\cuda >nul

call :iscc_bul
if not defined ISCC (
  winget install -e --id JRSoftware.InnoSetup --accept-source-agreements
  call :iscc_bul
)
if not defined ISCC (echo Inno Setup bulunamadi. & goto hata)
echo === Kurulum dosyasi hazirlaniyor ===
set DENEME=0
:paketle
if exist KlipBot-Kurulum.exe del /f /q KlipBot-Kurulum.exe
"%ISCC%" /Q kurulum.iss && goto hazir
set /a DENEME+=1
if %DENEME% GEQ 5 goto hata
echo Antivirus dosyayi kilitlemis olabilir, 15 saniye sonra yeniden deneniyor (%DENEME%/5)...
timeout /t 15 /nobreak >nul
goto paketle
:hazir
echo.
echo HAZIR: KlipBot-Kurulum.exe  (cift tikla ve kur)
pause
exit /b 0

:iscc_bul
set ISCC=
for /d %%D in ("%ProgramFiles(x86)%\Inno Setup*" "%ProgramFiles%\Inno Setup*" "%LOCALAPPDATA%\Programs\Inno Setup*") do if exist "%%~D\ISCC.exe" set "ISCC=%%~D\ISCC.exe"
exit /b 0

:hata
echo DERLEME TAMAMLANAMADI. Yukaridaki hatayi gonder.
pause
exit /b 1
