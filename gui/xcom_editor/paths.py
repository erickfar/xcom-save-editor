"""Locate XCOM save folders and enumerate save slots."""
from __future__ import annotations

import ctypes
import glob
import os
import struct
import sys
from dataclasses import dataclass
from typing import Iterable, List, Optional

from . import i18n
from .binary import ParseError, Reader
from .parser import parse_header, is_save_file
from .model import VERSION_ANDROID, VERSION_EU, VERSION_EW

__all__ = [
    "SaveLocation", "SaveInfo", "documents_dir", "detect_locations",
    "list_saves", "latest_save", "GAME_FOLDERS",
]

GAME_FOLDERS = {
    "eu": [
        "XCOM - Enemy Unknown", "XCom-Enemy-Unknown", "XCOM Enemy Unknown",
        "XCom Enemy Unknown",
    ],
    "ew": [
        "XCOM Enemy Within", "XCOM - Enemy Within", "XCom-Enemy-Within",
        "XCom Enemy Within",
    ],
}


@dataclass(frozen=True)
class SaveLocation:
    path: str
    game: str          # "EU", "EW" or "?"
    label: str

    @property
    def exists(self) -> bool:
        return os.path.isdir(self.path)


@dataclass
class SaveInfo:
    path: str
    name: str
    size: int
    mtime: float
    tactical: bool = False
    ironman: bool = False
    autosave: bool = False
    version: int = 0
    description: str = ""
    time: str = ""
    map_command: str = ""
    game_number: int = 0
    save_number: int = 0
    error: str = ""

    @property
    def kind_key(self) -> str:
        return "tactical" if self.tactical else "geoscape"

    @property
    def kind(self) -> str:
        return i18n.tr("Táctica") if self.tactical else i18n.tr("Geoscape")

    @property
    def game(self) -> str:
        if self.version == VERSION_EU:
            return "EU"
        if self.version == VERSION_EW:
            return "EW"
        if self.version == VERSION_ANDROID:
            return "Android"
        return "?"

    @property
    def slot(self) -> int:
        digits = "".join(ch for ch in self.name if ch.isdigit())
        return int(digits) if digits else 0


def _known_documents() -> Optional[str]:
    """Return the real Documents folder, following Windows folder redirection."""
    if sys.platform != "win32":
        return None
    try:
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8),
            ]

        folder_id = GUID(
            0xFDD39AD0, 0x238F, 0x46AF,
            (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7),
        )
        ptr = ctypes.c_wchar_p()
        hr = ctypes.windll.shell32.SHGetKnownFolderPath(
            ctypes.byref(folder_id), 0, None, ctypes.byref(ptr)
        )
        if hr == 0 and ptr.value:
            value = ptr.value
            ctypes.windll.ole32.CoTaskMemFree(ptr)
            return value
    except Exception:
        pass
    return None


def documents_dir() -> str:
    known = _known_documents()
    if known and os.path.isdir(known):
        return known
    home = os.path.expanduser("~")
    candidates = [
        os.path.join(home, "Documents"),
        os.path.join(home, "OneDrive", "Documents"),
        os.path.join(home, "OneDrive", "Documentos"),
        os.path.join(home, "Documentos"),
    ]
    for c in candidates:
        if os.path.isdir(c):
            return c
    return os.path.join(home, "Documents")


def _candidate_roots() -> List[str]:
    roots = []
    docs = documents_dir()
    roots.append(os.path.join(docs, "My Games"))
    # Some users keep a second Documents folder under OneDrive.
    home = os.path.expanduser("~")
    for extra in ("OneDrive", "OneDrive - Personal"):
        p = os.path.join(home, extra, "Documents", "My Games")
        if os.path.isdir(p):
            roots.append(p)
    # Proton/Wine prefix (Linux only, harmless elsewhere).
    for pattern in (
        os.path.expanduser("~/.local/share/feral-interactive/XCOM/*/savedata"),
        os.path.expanduser("~/.local/share/feral-interactive/XCOM/savedata"),
    ):
        roots.extend(glob.glob(pattern))
    return roots


def detect_locations(extra: Iterable[str] = ()) -> List[SaveLocation]:
    found: List[SaveLocation] = []
    seen = set()
    for root in _candidate_roots():
        for game, names in (("EU", GAME_FOLDERS["eu"]), ("EW", GAME_FOLDERS["ew"])):
            for name in names:
                path = os.path.join(root, name, "XComGame", "SaveData")
                key = os.path.normcase(os.path.abspath(path))
                if key in seen:
                    continue
                if os.path.isdir(path):
                    seen.add(key)
                    found.append(SaveLocation(path, game, f"{name} ({game})"))
    # Linux Feral layout
    for p in _candidate_roots():
        if p.endswith("savedata") and os.path.isdir(p):
            key = os.path.normcase(os.path.abspath(p))
            if key not in seen:
                seen.add(key)
                found.append(SaveLocation(p, "?", "XCOM (Linux/Proton)"))
    for path in extra:
        if not path or not os.path.isdir(path):
            continue
        key = os.path.normcase(os.path.abspath(path))
        if key in seen:
            continue
        seen.add(key)
        found.append(SaveLocation(path, "?", os.path.basename(path)))
    return found


def _header_only(path: str):
    with open(path, "rb") as fh:
        data = fh.read(1024)
    if len(data) < 1024:
        raise ParseError("archivo demasiado pequeño")
    r = Reader(data, 0, 0, "cabecera")
    return parse_header(r, verify_crc=False)


def list_saves(folder: str) -> List[SaveInfo]:
    result: List[SaveInfo] = []
    if not os.path.isdir(folder):
        return result
    for entry in os.scandir(folder):
        if not entry.is_file():
            continue
        name = entry.name
        if name.startswith(".") or name.lower() in {
            "profile.bin", "steam_autocloud.vdf",
        }:
            continue
        # Save files have no extension and are named saveNN.
        if not name.lower().startswith("save"):
            continue
        try:
            stat = entry.stat()
            info = SaveInfo(
                path=entry.path, name=name, size=stat.st_size,
                mtime=stat.st_mtime,
            )
            if not is_save_file(entry.path):
                info.error = "no parece una partida XCOM"
                result.append(info)
                continue
            hdr = _header_only(entry.path)
            info.tactical = hdr.tactical
            info.ironman = hdr.ironman
            info.autosave = hdr.autosave
            info.version = hdr.version
            info.description = hdr.save_description.text
            info.time = hdr.time.text
            info.map_command = hdr.map_command
            info.game_number = hdr.game_number
            info.save_number = hdr.save_number
        except Exception as exc:
            info.error = str(exc)
        result.append(info)
    result.sort(key=lambda s: (s.slot, s.name))
    return result


def latest_save(folder: str) -> Optional[SaveInfo]:
    items = [s for s in list_saves(folder) if not s.error]
    if not items:
        return None
    items.sort(key=lambda s: s.mtime, reverse=True)
    return items[0]
