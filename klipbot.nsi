Unicode true
!include MUI2.nsh
!define AD "KlipBot"
Name "${AD}"
OutFile "/tmp/build/KlipBot-Kurulum.exe"
InstallDir "$LOCALAPPDATA\Programs\KlipBot Studio"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "/tmp/build/paket/klipbot.ico"
!define MUI_UNICON "/tmp/build/paket/klipbot.ico"
!define MUI_WELCOMEPAGE_TEXT "KlipBot yayın kliplerini toplar, en iyi anları seçer ve dikey kısa videolar hazırlar.$\r$\n$\r$\nProgram ilk açılışta FFmpeg ve yapay zeka dosyalarını internetten indirir (birkaç GB). Bilgisayarında en az 30 GB boş yer olsun."
!define MUI_FINISHPAGE_RUN "$INSTDIR\KlipBot.exe"
!define MUI_FINISHPAGE_RUN_TEXT "KlipBot'u başlat"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Turkish"
Section
  SetOutPath "$INSTDIR"
  RMDir /r "$INSTDIR\python"
  File /r "/tmp/build/paket/*"
  WriteUninstaller "$INSTDIR\Kaldir.exe"
  CreateShortcut "$DESKTOP\${AD}.lnk" "$INSTDIR\KlipBot.exe"
  CreateShortcut "$SMPROGRAMS\${AD}.lnk" "$INSTDIR\KlipBot.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\KlipBotStudio" "DisplayName" "KlipBot"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\KlipBotStudio" "DisplayIcon" "$INSTDIR\klipbot.ico"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\KlipBotStudio" "UninstallString" '"$INSTDIR\Kaldir.exe"'
SectionEnd
; kaldirma yalniz program parcalarini siler: ayarlar, editler, marka ve muzik kullanicinindir
Section "Uninstall"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\__pycache__"
  RMDir /r "$INSTDIR\cuda"
  RMDir /r "$INSTDIR\yapay_zeka"
  RMDir /r "$INSTDIR\calisma"
  Delete "$INSTDIR\*.py"
  Delete "$INSTDIR\ffmpeg.exe"
  Delete "$INSTDIR\KlipBot.exe"
  Delete "$INSTDIR\klipbot.ico"
  Delete "$INSTDIR\klipbot.svg"
  Delete "$INSTDIR\Kaldir.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\${AD}.lnk"
  Delete "$SMPROGRAMS\${AD}.lnk"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\KlipBotStudio"
SectionEnd
