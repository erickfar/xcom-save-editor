"""LZO1X compression for XCOM saves.

The game stores its payload in 128 KiB blocks compressed with LZO1X.  We use a
tiny native helper (native/xcom_lzo.dll) built from the same minilzo sources as
the original xcomsave project.  Keeping the native code out of the GUI process
makes loading and saving fast while the parser stays pure Python and easy to
hack on.
"""
from __future__ import annotations

import ctypes
import os
import sys
from typing import Optional

__all__ = ["LzoError", "available", "decompress", "compress", "dll_path"]


class LzoError(RuntimeError):
    pass


_lib: Optional[ctypes.CDLL] = None


def _candidate_paths():
    env = os.environ.get("XCOM_LZO_DLL")
    if env:
        yield env
    here = os.path.dirname(os.path.abspath(__file__))
    roots = [
        here,
        os.path.dirname(os.path.dirname(here)),  # gui/
        os.path.dirname(os.path.dirname(os.path.dirname(here))),  # repo root
    ]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        roots.insert(0, meipass)
    for root in roots:
        for sub in ("native", os.path.join("gui", "native")):
            yield os.path.join(root, sub, "xcom_lzo.dll")
    # Development fallback: the research copy in the workspace.
    yield os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(here))),
                       "_research", "lzo", "xcom_lzo.dll")


def dll_path() -> Optional[str]:
    for path in _candidate_paths():
        if path and os.path.isfile(path):
            return os.path.abspath(path)
    return None


def _load() -> ctypes.CDLL:
    global _lib
    if _lib is not None:
        return _lib
    path = dll_path()
    if not path:
        raise LzoError(
            "No se encontró xcom_lzo.dll. Reinstala el editor o compílalo con "
            "native/build_native.bat."
        )
    try:
        lib = ctypes.CDLL(path)
    except OSError as exc:  # pragma: no cover - depends on the machine
        raise LzoError(f"No se pudo cargar {path}: {exc}") from exc

    u64 = ctypes.c_ulonglong
    ptr = ctypes.POINTER(ctypes.c_ubyte)

    lib.xcom_lzo_init.argtypes = []
    lib.xcom_lzo_init.restype = ctypes.c_int
    lib.xcom_lzo_decompress.argtypes = [ptr, u64, ptr, ctypes.POINTER(u64)]
    lib.xcom_lzo_decompress.restype = ctypes.c_int
    lib.xcom_lzo_compress.argtypes = [ptr, u64, ptr, ctypes.POINTER(u64)]
    lib.xcom_lzo_compress.restype = ctypes.c_int

    if lib.xcom_lzo_init() != 0:
        raise LzoError("lzo_init() falló")
    _lib = lib
    return lib


def available() -> bool:
    try:
        _load()
        return True
    except LzoError:
        return False


def decompress(data: bytes, expected_size: int) -> bytes:
    """Decompress one LZO block.  ``expected_size`` comes from the block header."""
    if expected_size < 0:
        raise LzoError("tamaño de bloque negativo")
    if expected_size == 0:
        return b""
    lib = _load()
    src = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    dst = (ctypes.c_ubyte * expected_size)()
    out_len = ctypes.c_ulonglong(expected_size)
    rc = lib.xcom_lzo_decompress(src, len(data), dst, ctypes.byref(out_len))
    if rc != 0:
        raise LzoError(f"LZO decompress rc={rc}")
    if out_len.value != expected_size:
        raise LzoError(
            f"LZO devolvió {out_len.value} bytes, se esperaban {expected_size}"
        )
    return bytes(dst[: out_len.value])


def compress(data: bytes) -> bytes:
    """Compress one block with LZO1X-1."""
    lib = _load()
    src = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    # Worst case for LZO1X: input + input/16 + 64 + 3.
    cap = len(data) + len(data) // 16 + 64 + 3
    dst = (ctypes.c_ubyte * cap)()
    out_len = ctypes.c_ulonglong(cap)
    rc = lib.xcom_lzo_compress(src, len(data), dst, ctypes.byref(out_len))
    if rc != 0:
        raise LzoError(f"LZO compress rc={rc}")
    return bytes(dst[: out_len.value])
