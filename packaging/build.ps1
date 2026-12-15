<#
    build.ps1 — construit les deux livrables de Restauration Vidéo :
      1. dist/VRestore/                         (dossier autonome)
      2. dist/VRestore-portable-<version>.zip   (version portable)
      3. dist/RestaurationVideo-Setup-<version>.exe  (si Inno Setup présent)

    Prérequis : voir packaging/README.md.
#>
$ErrorActionPreference = "Stop"

$Root = Split-Path $PSScriptRoot -Parent
$Py   = Join-Path $Root ".venv/Scripts/python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }

# --- Version (depuis pyproject.toml) ----------------------------------------
$pyproject = Get-Content (Join-Path $Root "pyproject.toml") -Raw
$Version = ([regex]::Match($pyproject, '(?m)^\s*version\s*=\s*"([^"]+)"')).Groups[1].Value
if (-not $Version) { throw "Version introuvable dans pyproject.toml" }
Write-Host "== Construction de Restauration Vidéo $Version =="

# --- 1. FFmpeg embarqué ------------------------------------------------------
& pwsh -NoProfile -File (Join-Path $PSScriptRoot "fetch-ffmpeg.ps1")
if ($LASTEXITCODE -ne 0) { throw "fetch-ffmpeg.ps1 a échoué." }

# --- 2. PyInstaller ----------------------------------------------------------
Write-Host "== PyInstaller =="
Push-Location $Root
try {
    & $Py -m PyInstaller "packaging/vrestore.spec" --noconfirm `
        --distpath "dist" --workpath "build"
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller a échoué." }
}
finally { Pop-Location }

$AppDir = Join-Path $Root "dist/VRestore"
$Exe    = Join-Path $AppDir "VRestore.exe"
if (-not (Test-Path $Exe)) { throw "VRestore.exe introuvable après construction." }

# LISEZMOI visible à la racine du dossier (à côté de l'exe), pas seulement
# enfoui dans _internal : c'est la consigne que l'utilisateur du portable doit voir.
Copy-Item (Join-Path $Root "LISEZMOI.txt") (Join-Path $AppDir "LISEZMOI.txt") -Force

# --- 3. ZIP portable ---------------------------------------------------------
$Zip = Join-Path $Root "dist/VRestore-portable-$Version.zip"
if (Test-Path $Zip) { Remove-Item $Zip -Force }
Write-Host "== Compression du portable =="
Compress-Archive -Path $AppDir -DestinationPath $Zip
Write-Host "Portable : $Zip"

# --- 4. Installateur Inno Setup (optionnel) ----------------------------------
$Iscc = (Get-Command ISCC.exe -ErrorAction SilentlyContinue)?.Source
if ($Iscc) {
    Write-Host "== Installateur Inno Setup =="
    & $Iscc "/DAppVersion=$Version" (Join-Path $PSScriptRoot "installateur.iss")
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup (ISCC) a échoué." }
    Write-Host "Installateur : dist/RestaurationVideo-Setup-$Version.exe"
} else {
    Write-Warning "Inno Setup (ISCC.exe) introuvable — étape installateur sautée."
    Write-Warning "Installez-le depuis https://jrsoftware.org/isdl.php pour produire l'installateur."
}

Write-Host "== Terminé =="
