; Inno Setup script for Odhikar News Auto Publisher
#define AppName "Odhikar News Auto Publisher"
#define AppVersion "1.0.0"
#define AppExe "OdhikarNewsAutoPublisher.exe"

[Setup]
AppId={{6F1B2C3D-4E5F-4A6B-9C8D-0E1F2A3B4C5D}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\OdhikarNewsAutoPublisher
DefaultGroupName={#AppName}
OutputDir=..\dist
OutputBaseFilename=OdhikarNewsAutoPublisher_Setup
SetupIconFile=..\assets\app_icon.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\dist\OdhikarNewsAutoPublisher\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\{#AppExe}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Parameters: "--install-browser"; StatusMsg: "Installing the automation browser (Chromium), please wait..."; Flags: runhidden waituntilterminated
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent
