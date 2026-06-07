# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec file for 奶蛙桌面宠物 (macOS .app)"""
import os
from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

# 收集根目录图片资源
root_files = []
for f in os.listdir('.'):
    if f.endswith(('.png', '.jpg', '.mp4')):
        root_files.append((f, '.'))

# 收集动画帧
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
    hiddenimports=['PIL', 'PIL.Image', 'PIL.ImageOps', 'PIL.ImageTk', 'numpy', 'tkinter', 'socket', 'collections', 'platform'],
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
    # macOS icon - 如果有 .icns 文件则使用，否则 PyInstaller 会用默认图标
    icon='图标1.icns' if os.path.exists('图标1.icns') else None,
)

# macOS .app 打包
app = BUNDLE(
    exe,
    name='奶蛙桌面宠物.app',
    icon='图标1.icns' if os.path.exists('图标1.icns') else None,
    bundle_identifier='com.naiwa.pet',
    info_plist={
        'NSHighResolutionCapable': True,
        'LSUIElement': True,  # 不显示在 Dock 中（桌面宠物）
    },
)
