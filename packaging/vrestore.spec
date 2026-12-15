# -*- mode: python ; coding: utf-8 -*-
# Recette PyInstaller (mode dossier) pour Restauration Vidéo.
# Construire via : packaging/build.ps1 (qui récupère d'abord FFmpeg).
import os

ROOT = os.path.dirname(os.path.abspath(SPECPATH))

datas = [
    (os.path.join(ROOT, "resources", "ffmpeg", "ffmpeg.exe"), "resources/ffmpeg"),
    (os.path.join(ROOT, "resources", "ffmpeg", "ffprobe.exe"), "resources/ffmpeg"),
    (os.path.join(ROOT, "vrestore_gui", "style.qss"), "vrestore_gui"),
    (os.path.join(ROOT, "LISEZMOI.txt"), "."),
    (os.path.join(ROOT, "licenses", "vrestore-LICENSE.txt"), "licenses"),
    (os.path.join(ROOT, "licenses", "PySide6-Qt-LGPL.txt"), "licenses"),
    (os.path.join(ROOT, "licenses", "ffmpeg", "FFmpeg-LICENSE.txt"), "licenses/ffmpeg"),
    (os.path.join(ROOT, "licenses", "ffmpeg", "SOURCES.txt"), "licenses/ffmpeg"),
]

a = Analysis(
    [os.path.join(ROOT, "packaging", "vrestore_lanceur.py")],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VRestore",
    console=False,
    icon=os.path.join(ROOT, "packaging", "icone.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="VRestore",
)
