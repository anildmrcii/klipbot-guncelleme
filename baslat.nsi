Unicode true
Name "KlipBot"
OutFile "/tmp/build/paket/KlipBot.exe"
Icon "/tmp/build/paket/klipbot.ico"
RequestExecutionLevel user
SilentInstall silent
VIProductVersion "2.0.0.0"
VIAddVersionKey "ProductName" "KlipBot"
VIAddVersionKey "FileDescription" "KlipBot"
VIAddVersionKey "FileVersion" "2.0"
VIAddVersionKey "LegalCopyright" ""
Section
  SetOutPath "$EXEDIR"
  Exec '"$EXEDIR\python\pythonw.exe" "$EXEDIR\app.py"'
SectionEnd
