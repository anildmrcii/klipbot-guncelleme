; KlipBot kurulum dosyasi (Inno Setup). DERLE.bat calistirir.
[Setup]
AppName=KlipBot
AppVersion=1.0
DefaultDirName={localappdata}\Programs\KlipBot
DefaultGroupName=KlipBot
PrivilegesRequired=lowest
OutputDir=.
OutputBaseFilename=KlipBot-Kurulum
SetupIconFile=klipbot.ico
UninstallDisplayIcon={app}\KlipBot.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: masaustu; Description: "Masaüstüne kısayol koy"

[InstallDelete]
Type: filesandordirs; Name: "{app}\kod"

[Files]
Source: "calisma\dist\KlipBot\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "calisma\paket\ffmpeg.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "calisma\paket\cuda\*.dll"; DestDir: "{app}\cuda"; Flags: ignoreversion skipifsourcedoesntexist
; Onceki klasordeki ayarlar ve dosyalar: kurulum dosyasina gomulmez, yalniz bu bilgisayardan kopyalanir
Source: "{%USERPROFILE}\Documents\KlipBot\ayarlar.json"; DestDir: "{app}"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall
Source: "{%USERPROFILE}\Documents\KlipBot\marka\*"; DestDir: "{app}\marka"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall recursesubdirs createallsubdirs
Source: "{%USERPROFILE}\Documents\KlipBot\muzik\*"; DestDir: "{app}\muzik"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall recursesubdirs createallsubdirs
Source: "{%USERPROFILE}\Documents\KlipBot\efektler\*"; DestDir: "{app}\efektler"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall recursesubdirs createallsubdirs
Source: "{%USERPROFILE}\Documents\KlipBot\editler\*"; DestDir: "{app}\editler"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall recursesubdirs createallsubdirs

[Icons]
Name: "{group}\KlipBot"; Filename: "{app}\KlipBot.exe"
Name: "{userdesktop}\KlipBot"; Filename: "{app}\KlipBot.exe"; Tasks: masaustu

[Run]
Filename: "{app}\KlipBot.exe"; Description: "KlipBot'u başlat"; Flags: nowait postinstall skipifsilent
