# -*- mode: python ; coding: utf-8 -*-
"""B 方案：便携目录（onedir），启动快、便于 zip 分发"""
import os

SKILL = "C:/Users/jaeye/.workbuddy/skills/pdf-watermark-batch"

a = Analysis(
    ["gui_app.py"],
    pathex=[SKILL + "/scripts", SKILL + "/app"],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        "pymupdf_layout", "pymupdf4llm",
        "numpy", "onnxruntime", "pandas", "PIL", "matplotlib", "scipy",
        "pytest", "setuptools", "pip", "wheel", "IPython", "notebook",
    ],
    noarchive=False,
)


def _drop(entry):
    p = entry[0].replace("\\", "/").lower()
    return not ("pymupdf/layout" in p or "mupdf-devel" in p)


a.datas = [d for d in a.datas if _drop(d)]
a.binaries = [b for b in a.binaries if _drop(b)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PDF批量水印",
    debug=False,
    bootloader_ignore_signals=False,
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
    name="PDF批量水印_便携版",
)
