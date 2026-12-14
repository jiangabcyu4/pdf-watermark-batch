# -*- mode: python ; coding: utf-8 -*-
"""A 方案：精简单文件 exe（剔除 ONNX 版面分析模型、C 头文件、无关科学计算库）"""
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
    a.binaries,
    a.datas,
    [],
    name="PDF批量水印",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
)
