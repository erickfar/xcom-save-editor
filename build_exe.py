#!/usr/bin/env python3
"""Build the Windows executable with PyInstaller.

Usage:
    python build_exe.py            # one-folder build (recommended)
    python build_exe.py --onefile  # single executable

The native LZO helper is bundled next to the executable.  PyInstaller must be
installed in the interpreter running this script:
    python -m pip install pyinstaller
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
NAME = "XCOM_Save_Editor"
GUI = os.path.join(ROOT, "gui")
ENTRY = os.path.join(GUI, "run_editor.py")
NATIVE = os.path.join(GUI, "native", "xcom_lzo.dll")
ASSETS = os.path.join(GUI, "assets")
ICON = os.path.join(ASSETS, "xcom_editor.ico")
DIST = os.path.join(ROOT, "dist")
BUILD = os.path.join(ROOT, "build")


def main() -> int:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller no está instalado. Ejecuta:")
        print("  python -m pip install pyinstaller")
        return 1
    if not os.path.isfile(NATIVE):
        print(f"Falta {NATIVE}. Compílalo con gui/native/build_native.bat.")
        return 1

    onefile = "--onefile" in sys.argv
    args = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed",
        "--name", NAME,
        "--distpath", DIST,
        "--workpath", BUILD,
        "--paths", GUI,
        "--add-data", f"{NATIVE}{os.pathsep}native",
        "--add-data", f"{ASSETS}{os.pathsep}assets",
        "--hidden-import", "xcom_editor",
    ]
    if os.path.isfile(ICON):
        args += ["--icon", ICON]
    args.append("--onefile" if onefile else "--onedir")
    args.append(ENTRY)

    print("Ejecutando:", " ".join(args))
    result = subprocess.run(args, cwd=ROOT)
    if result.returncode != 0:
        return result.returncode

    out = os.path.join(DIST, NAME + (".exe" if onefile else ""))
    print(f"\nListo: {out}")
    if not onefile:
        # Ship the documentation next to the executable.
        for name in ("README.md", "README.es.md", "README.ru.md",
                     "README.de.md", "README.pl.md", "README.fr.md",
                     "LEEME.md", "CHANGELOG.md", "LICENSE", "NOTICE"):
            src = os.path.join(ROOT, name)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(DIST, NAME, name))
        docs = os.path.join(ROOT, "docs")
        if os.path.isdir(docs):
            shutil.copytree(docs, os.path.join(DIST, NAME, "docs"), dirs_exist_ok=True)
        archive = shutil.make_archive(os.path.join(DIST, NAME + "_portable"), "zip",
                                      os.path.join(DIST, NAME))
        print(f"ZIP portable: {archive}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
