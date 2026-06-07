# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec file for 奶蛙桌面宠物"""
import os
from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

root_files = []
for f in os.listdir('.'):
    if f.endswith(('.png', '.jpg', '.mp4')):
        root_files.append((f, '.'))

laugh_frames = []
if os.path.isdir('laugh_frames'):
    for f in os.listdir('laugh_frames'):
        laugh_frames.append((os.path.join('laugh_frames', f), 'laugh_frames'))

walk_frames = []
if os.path.isdir('walk_frames'):
    for f in os.listdir('walk_frames'):
        walk_frames.append((os.path.join('walk_frames', f), 'walk_frames'))

added_files = root_files + laugh_frames + walk_frames

a = Analysis(
    ['idle_pet.py'],
    pathex=[],
    binaries=[],
    datas=added_files,
    hiddenimports=['PIL', 'PIL.Image', 'PIL.ImageOps', 'PIL.ImageTk', 'numpy', 'cv2', 'tkinter', 'socket', 'collections', 'scipy'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='奶蛙桌面宠物',
    debug=False,
    strip=False,
    upx=True,
    console=False,
    icon='图标1.ico',
)
