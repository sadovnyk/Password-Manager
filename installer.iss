; Inno Setup script for Password Manager.
; Build the app first:
;   .venv\Scripts\python.exe -m PyInstaller --clean --noconfirm --onedir --noconsole --collect-all customtkinter --icon assets\icon.ico --add-data "assets\icon.ico;assets" --name PasswordManager GUI.py
; Then compile:  ISCC.exe installer.iss   ->  Output\PasswordManager_Setup.exe
;
; Vaults are stored in %APPDATA%\PasswordManager (see password_manager.py),
; so installing into Program Files is safe and uninstall never touches user data.

#define MyAppName "Password Manager"
#define MyAppVersion "1.0"
#define MyAppExeName "PasswordManager.exe"

[Setup]
AppId={{EB327CB9-5408-4128-8554-D4E1100CE4F0}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Let the user choose: install for all users (admin) or just for themselves (no admin).
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=Output
OutputBaseFilename=PasswordManager_Setup
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=assets\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "ukrainian"; MessagesFile: "compiler:Languages\Ukrainian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\PasswordManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
