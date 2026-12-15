# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for EKKO — single-file Windows EXE (onefile)."""

import os
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_delvewheel_libs_directory,
    collect_dynamic_libs,
    collect_submodules,
    copy_metadata,
)

BACKEND = Path(SPECPATH)
ROOT = BACKEND.parent
SRC = BACKEND / "src"
PKG = SRC / "ekko"

datas = [
    # AI prompts
    (str(PKG / "ai" / "prompts"), os.path.join("ekko", "ai", "prompts")),
    # Built frontend (produced by `bun run build` before PyInstaller)
    (str(ROOT / "frontend" / "dist"), "frontend"),
    (str(ROOT / "LICENSE"), "."),
]
datas += collect_data_files("litellm", excludes=["proxy/**", "**/tests/**"])
datas += copy_metadata("soxr")
binaries = collect_dynamic_libs("azure.cognitiveservices.speech")
# SoXR's Windows wheel stores its native runtime beside the Python package.
datas, binaries = collect_delvewheel_libs_directory("soxr", datas=datas, binaries=binaries)
hiddenimports = [
    # Uvicorn internals
    "uvicorn.logging",
    "uvicorn.lifespan.on",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.protocols.websockets.wsproto_impl",
    # EKKO submodules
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

# Onefile: frontend, prompts, and native libraries all ship inside ekko.exe and
# unpack to a per-run temp directory (sys._MEIPASS). Each running instance shows
# as two ekko.exe processes: the bootloader that unpacks and later cleans up, and
# the Python child that serves. UPX stays off: compressed DLLs trigger antivirus
# false positives and break some native extensions.
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ekko",
    icon=str(ROOT / "frontend" / "public" / "favicon.ico"),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
)
