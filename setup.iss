[Setup]
AppId={{1ECEF416-395B-4460-938D-5B388FE7346C}
AppName=ITS Lane Monitor
AppVersion=1.1.0
DefaultDirName={localappdata}\Programs\ITS Lane Monitor
DefaultGroupName=ITS Lane Monitor
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableProgramGroupPage=yes
AllowNoIcons=yes
OutputDir=dist
OutputBaseFilename=ITS-Lane-Monitor-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\runtime\python.exe

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
Type: files; Name: "{app}\assets\detector\model.xml"
Type: files; Name: "{app}\assets\detector\model.bin"
Type: files; Name: "{app}\assets\detector\model.meta"

[Files]
Source: "Start.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "*.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "requirements.txt"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs
Source: "engine\*"; DestDir: "{app}\engine"; Excludes: "__pycache__,*.pyc"; Flags: ignoreversion recursesubdirs
Source: "static\*"; DestDir: "{app}\static"; Flags: ignoreversion recursesubdirs
Source: "runtime\*"; DestDir: "{app}\runtime"; Excludes: "__pycache__,*.pyc"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\ITS Lane Monitor"; Filename: "{app}\Start.cmd"; WorkingDir: "{app}"
Name: "{autodesktop}\ITS Lane Monitor"; Filename: "{app}\Start.cmd"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Start.cmd"; Description: "{cm:LaunchProgram,ITS Lane Monitor}"; WorkingDir: "{app}"; Flags: postinstall shellexec nowait skipifsilent
