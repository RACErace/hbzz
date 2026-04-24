# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

from PyInstaller.utils.hooks import collect_all


project_root = Path.cwd()
resource_root = project_root

datas = [
    (str(resource_root / "merged.json"), "."),
    (str(resource_root / "reference"), "reference"),
    (str(resource_root / "assets"), "assets"),
]
binaries = []
hiddenimports = [
    "cv2",
    "mss",
    "rapidfuzz",
    "win32gui",
    "win32con",
    "pydirectinput",
]

for package_name in ("paddleocr", "paddlex", "paddle"):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(package_name)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

a = Analysis(
    ["worker/app.py"],
    pathex=[str(project_root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="hbzz-worker",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="hbzz-worker",
)
