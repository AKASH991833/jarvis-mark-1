[Setup]
AppId=JarvisMarkXAlpha
AppName=Jarvis Mark X
AppVersion=5.0.0-alpha.1
DefaultDirName={localappdata}\Programs\JarvisMarkX
DefaultGroupName=Jarvis Mark X
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Jarvis-Mark-X-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
[Files]
Source: "jarvis\*.py"; DestDir: "{app}\jarvis"; Flags: ignoreversion
Source: "markx.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "markx.html"; DestDir: "{app}"; Flags: ignoreversion
Source: "setup_markx.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "run_markx.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "requirements-markx.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "requirements-sensors.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: ".env.example"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "VERSION"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\Jarvis Mark X"; Filename: "{app}\run_markx.bat"; WorkingDir: "{app}"
Name: "{group}\Repair dependencies"; Filename: "{app}\setup_markx.bat"; WorkingDir: "{app}"
Name: "{group}\Uninstall"; Filename: "{uninstallexe}"
[Run]
Filename: "{app}\setup_markx.bat"; WorkingDir: "{app}"; Description: "Set up packages and Chromium (requires Python 3.11 and internet)"; Flags: postinstall shellexec skipifsilent
