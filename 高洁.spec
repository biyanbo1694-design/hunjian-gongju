# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['src\\storyboard_mix_lite\\__main__.py'],
    pathex=['C:\\Users\\Administrator\\Desktop\\混剪\\Storyboard Mix Lite\\src'],
    binaries=[],
    datas=[('C:\\Users\\Administrator\\Desktop\\混剪\\Storyboard Mix Lite\\src\\\\storyboard_mix_lite\\\\ui\\\\assets', 'storyboard_mix_lite/ui/assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='高洁',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['C:\\Users\\Administrator\\Desktop\\混剪\\Storyboard Mix Lite\\src\\storyboard_mix_lite\\ui\\assets\\gaojie.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='高洁',
)
