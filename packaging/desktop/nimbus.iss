; Windows installer. Installs for the current user, so it needs no administrator.
#ifndef Version
  #error Pass /DVersion=x.y.z
#endif

[Setup]
AppId=io.github.lotmik.Nimbus
AppName=Nimbus
AppVersion={#Version}
AppVerName=Nimbus {#Version}
AppPublisher=lotmik
AppPublisherURL=https://github.com/lotmik/nimbus
AppSupportURL=https://github.com/lotmik/nimbus/issues
VersionInfoVersion={#Version}
SourceDir=..\..
OutputDir=dist
OutputBaseFilename=Nimbus-Setup
SetupIconFile=build\icons\nimbus.ico
UninstallDisplayIcon={app}\Nimbus.exe
DefaultDirName={autopf}\Nimbus
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
CloseApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\Nimbus\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Nimbus"; Filename: "{app}\Nimbus.exe"

[Run]
Filename: "{app}\Nimbus.exe"; Description: "{cm:LaunchProgram,Nimbus}"; Flags: nowait postinstall skipifsilent

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "Nimbus"; ValueType: none; Flags: dontcreatekey uninsdeletevalue

[Code]
procedure StopNimbus();
var
  Code: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM Nimbus.exe', '', SW_HIDE,
    ewWaitUntilTerminated, Code);
  Sleep(500);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopNimbus();
  Result := '';
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if Step = usUninstall then
    StopNimbus();
end;
