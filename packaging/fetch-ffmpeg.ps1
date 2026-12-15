<#
    fetch-ffmpeg.ps1 — récupère un build FFmpeg GPL statique (Windows x64) et
    dépose ffmpeg.exe + ffprobe.exe dans resources/ffmpeg/.

    Build épinglé (versionné, donc reproductible) : gyan.dev « full_build »
    (GPL, statique), qui inclut libx264, libx265 et libvidstab — requis par
    l'application. Les binaires ne sont pas versionnés dans git.
#>
$ErrorActionPreference = "Stop"

# --- Build épinglé -----------------------------------------------------------
$Version      = "7.1"
$Url          = "https://github.com/GyanD/codexffmpeg/releases/download/$Version/ffmpeg-$Version-full_build.zip"
$SourcesUrl   = "https://github.com/GyanD/codexffmpeg/releases/tag/$Version"
# Empreinte SHA256 de l'archive (vide = non épinglée : le script l'affiche
# puis continue ; renseignez-la pour verrouiller la reproductibilité).
$ExpectedSha256 = "FA074A46B7BB862E37AA27CCD0522D22A1FE90AEC3A950C8E0C0C8622E0A03D1"

# --- Chemins -----------------------------------------------------------------
$Root       = Split-Path $PSScriptRoot -Parent
$TargetDir  = Join-Path $Root "resources/ffmpeg"
$LicenseDir = Join-Path $Root "licenses/ffmpeg"
$FfmpegExe  = Join-Path $TargetDir "ffmpeg.exe"
$FfprobeExe = Join-Path $TargetDir "ffprobe.exe"

if ((Test-Path $FfmpegExe) -and (Test-Path $FfprobeExe)) {
    Write-Host "FFmpeg déjà présent dans resources/ffmpeg/ — rien à faire."
    exit 0
}

New-Item -ItemType Directory -Force -Path $TargetDir  | Out-Null
New-Item -ItemType Directory -Force -Path $LicenseDir | Out-Null

$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("vrestore_ffmpeg_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$zip = Join-Path $tmp "ffmpeg.zip"

try {
    Write-Host "Téléchargement de FFmpeg GPL $Version (~169 Mo)…"
    Invoke-WebRequest -Uri $Url -OutFile $zip -TimeoutSec 600

    $hash = (Get-FileHash -Algorithm SHA256 -Path $zip).Hash
    if ([string]::IsNullOrWhiteSpace($ExpectedSha256)) {
        Write-Warning "SHA256 non épinglé. Empreinte calculée : $hash"
        Write-Warning "Renseignez `$ExpectedSha256 dans ce script pour verrouiller la version."
    } elseif ($hash -ne $ExpectedSha256) {
        throw "Empreinte SHA256 inattendue.`n  attendue : $ExpectedSha256`n  obtenue  : $hash"
    } else {
        Write-Host "Empreinte SHA256 vérifiée."
    }

    Write-Host "Extraction…"
    Expand-Archive -Path $zip -DestinationPath $tmp -Force

    $ffmpegSrc  = Get-ChildItem -Path $tmp -Recurse -Filter "ffmpeg.exe"  | Select-Object -First 1
    $ffprobeSrc = Get-ChildItem -Path $tmp -Recurse -Filter "ffprobe.exe" | Select-Object -First 1
    if (-not $ffmpegSrc -or -not $ffprobeSrc) { throw "ffmpeg.exe/ffprobe.exe introuvables dans l'archive." }

    Copy-Item $ffmpegSrc.FullName  $FfmpegExe  -Force
    Copy-Item $ffprobeSrc.FullName $FfprobeExe -Force

    # Licence + indication des sources (conformité GPL).
    $licenseSrc = Get-ChildItem -Path $tmp -Recurse -Include "LICENSE", "LICENSE.txt", "COPYING*" | Select-Object -First 1
    if ($licenseSrc) { Copy-Item $licenseSrc.FullName (Join-Path $LicenseDir "FFmpeg-LICENSE.txt") -Force }
    @"
FFmpeg — build GPL statique
Version    : $Version (gyan.dev « full_build »)
Archive    : $Url
Sources    : $SourcesUrl
            https://ffmpeg.org/download.html (code source de FFmpeg)

Ce binaire est distribué sous licence GPL. Il inclut libx264, libx265 et
libvidstab (composants GPL requis par l'application). FFmpeg est appelé comme
programme séparé (sous-processus) ; le code de l'application reste sous sa
propre licence.
"@ | Set-Content -Path (Join-Path $LicenseDir "SOURCES.txt") -Encoding UTF8

    Write-Host "OK : ffmpeg.exe et ffprobe.exe installés dans resources/ffmpeg/."
}
finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}
