# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：onedir 绿色文件夹 + 无头 Chromium 外置。

运行：cd 到项目根目录后
    .venv\Scripts\pyinstaller.exe --clean --noconfirm packaging\veggie_poster.spec
产物：dist\veggie_poster_gui\（再由 build.bat 补齐 assets/config/.env/无头浏览器）
"""
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

# 项目根目录（spec 位于 packaging/ 下）
ROOT = Path(SPECPATH).parent

# Playwright 自带 PyInstaller hook，这里再用 collect_all 兜底收集驱动与 node 文件
datas, binaries, hiddenimports = collect_all("playwright")

# 模板与样式内嵌到 _MEIPASS（只读）；render.py 用 sys._MEIPASS 定位
datas += [
    (str(ROOT / "veggie_poster" / "templates"), "templates"),
    (str(ROOT / "veggie_poster" / "static"), "static"),
]

a = Analysis(
    [str(ROOT / "veggie_poster" / "gui.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="veggie_poster_gui",
    debug=False,
    strip=False,
    upx=False,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="veggie_poster_gui",
)
