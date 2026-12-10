# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Ekko — local-only Windows EXE (onedir)."""

import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

BACKEND = Path(SPECPATH)
ROOT = BACKEND.parent
SRC = BACKEND / "src"
PKG = SRC / "ekko"

datas = [
    # AI prompts
    (str(PKG / "ai" / "prompts"), os.path.join("ekko", "ai", "prompts")),
    # Built frontend (produced by `bun run build` before PyInstaller)
    (str(ROOT / "frontend" / "dist"), "frontend"),
]
datas += collect_data_files("litellm", excludes=["proxy/**", "**/tests/**"])
binaries = collect_dynamic_libs("azure.cognitiveservices.speech")
hiddenimports = [
    # Uvicorn internals
    "uvicorn.logging",
    "uvicorn.lifespan.on",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.protocols.websockets.wsproto_impl",
    # Ekko submodules
    "ekko.composition.app_factory",
    "ekko.config.settings",
    "ekko.presentation.api.routes",
    # Pydantic
    "pydantic",
    "pydantic_settings",
    "tiktoken_ext.openai_public",
]
# LiteLLM's native bridge imports its Python callbacks by name.
hiddenimports += collect_submodules("litellm.rust_bridge")

a = Analysis(
    [str(BACKEND / "src" / "ekko" / "cli" / "run_app.py")],
    pathex=[str(SRC)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "playwright",
        "storybook",
        "gunicorn",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ekko",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ekko",
)

