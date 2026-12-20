; Installateur Windows français de Restauration Vidéo (Inno Setup 6).
; Compilé par packaging/build.ps1, qui passe /DAppVersion=<version>.

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
#define AppName "Restauration Vidéo"
#define AppExe "VRestore.exe"

[Setup]
AppId={{8F2A6C14-9B3D-4E57-A1C8-7D0E5F2B9A41}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=les auteurs de Restauration Vidéo
DefaultDirName={autopf}\Restauration Video
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=RestaurationVideo-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; x64compatible : Windows x64, et ARM64 via l'émulation x64 (recommandé par
; Inno Setup 6.3+ ; « x64 » est déprécié).
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\licenses\vrestore-LICENSE.txt
UninstallDisplayIcon={app}\{#AppExe}
SetupIconFile=icone.ico

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Créer un raccourci sur le Bureau"; GroupDescription: "Raccourcis :"

[Files]
Source: "..\dist\VRestore\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Lancer {#AppName}"; Flags: nowait postinstall skipifsilent

[Messages]
; Consigne SmartScreen (application non signée) affichée dès l'accueil.
french.WelcomeLabel2=Cet assistant va installer [name] sur votre ordinateur.%n%nAu premier lancement, Windows peut afficher « Windows a protégé votre PC ». C'est normal pour une application récente non signée, et sans danger : cliquez sur « Informations complémentaires », puis sur « Exécuter quand même ».
