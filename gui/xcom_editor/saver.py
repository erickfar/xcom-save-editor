"""Writing edited XCOM saves.

Edits are applied as byte patches over the original decompressed payload, so
everything we do not understand (notably the large tactical tail) is preserved
byte for byte.  The payload is then recompressed and both CRCs are rebuilt.
"""
from __future__ import annotations

import os
import shutil
import struct
import tempfile
import time
from typing import Optional, Tuple

from . import i18n
from .binary import ParseError, UPK_MAGIC, COMPRESSED_START, crc32b
from .model import (
    SaveFile, Property, XString, VERSION_EU,
)
from . import lzo
from .parser import parse_bytes

__all__ = ["rebuild", "save_file", "apply_patches"]

CHUNK_SIZE = 0x20000
CHUNK_FLAGS = 0x20000


def _compress_payload(raw: bytes, version: int) -> bytes:
    out = bytearray()
    pos = 0
    while pos < len(raw):
        chunk = raw[pos:pos + CHUNK_SIZE]
        comp = lzo.compress(chunk)
        out += struct.pack(
            "<IIIIII", UPK_MAGIC, CHUNK_FLAGS, len(comp), len(chunk),
            len(comp), len(chunk),
        )
        out += comp
        pos += len(chunk)
    if not out:
        raise ParseError("no hay datos que comprimir")
    return bytes(out)


def apply_patches(uncompressed: bytes, patches: dict) -> bytes:
    if not patches:
        return uncompressed
    data = bytearray(uncompressed)
    for offset, payload in sorted(patches.items()):
        if offset < 0 or offset + len(payload) > len(data):
            raise ParseError(f"parche fuera de rango @0x{offset:x}")
        data[offset:offset + len(payload)] = payload
    return bytes(data)


def rebuild(save: SaveFile) -> bytes:
    """Return a complete, CRC-correct .sav image for ``save``."""
    if save.rebuild_needed:
        # Length-changing edits are serialised from the model.  The serializer
        # has been verified to reproduce the original payload byte-for-byte.
        from .serializer import encode_raw
        raw = encode_raw(save)
    else:
        raw = apply_patches(save.uncompressed, save.patches)
    compressed = _compress_payload(raw, save.version)

    header = bytearray(save.original[:1024])
    # Header edits (currently only fixed-size flags) are applied verbatim.
    for offset, payload in save.header_patches.items():
        header[offset:offset + len(payload)] = payload

    # Compressed-data CRC lives in the header.
    struct.pack_into("<I", header, save.header.crc_offset, crc32b(compressed))
    # Header CRC (PC versions only).
    if save.version != 0x13:
        hdr_len = save.header.header_len
        struct.pack_into("<i", header, 1016, hdr_len)
        struct.pack_into("<I", header, 1020, crc32b(bytes(header[:hdr_len])))

    result = bytes(header) + compressed
    return result


def _verify(save: SaveFile, result: bytes):
    """Parse the rebuilt image and make sure the edit did not damage anything."""
    check = parse_bytes(result, save.path, verify_crc=True)
    if check.header.version != save.header.version:
        raise ParseError("verificación: cambió la versión de la partida")
    if check.header.tactical != save.header.tactical:
        raise ParseError("verificación: cambió el tipo de partida")
    if check.trailing != save.trailing:
        raise ParseError("verificación: se alteró la sección desconocida")
    if len(check.chunks) != len(save.chunks):
        raise ParseError("verificación: cambió el número de bloques")
    # Verify that the edited values are visible after the round trip.
    new_raw = check.uncompressed
    if not save.rebuild_needed:
        for offset, payload in save.patches.items():
            if new_raw[offset:offset + len(payload)] != payload:
                raise ParseError(f"verificación: el parche @0x{offset:x} no se aplicó")
    return check


def _backup_path(target: str, backup_dir: str) -> str:
    stamp = time.strftime("%Y%m%d_%H%M%S")
    folder = os.path.join(backup_dir, stamp)
    os.makedirs(folder, exist_ok=True)
    base = os.path.basename(target)
    dest = os.path.join(folder, base)
    n = 1
    while os.path.exists(dest):
        dest = os.path.join(folder, f"{base}.{n}")
        n += 1
    return dest


def save_file(save: SaveFile, target: Optional[str] = None,
              backup_dir: Optional[str] = None, verify: bool = True) -> str:
    """Write the edited save atomically and keep a backup of the old file.

    Returns the path that was written.
    """
    target = target or save.path
    if not save.dirty:
        return target
    if save.tactical and save.rebuild_needed:
        raise ParseError(i18n.tr(
            "No se puede reconstruir una partida táctica con cambios de tamaño; "
            "usa valores del mismo tamaño."
        ))
    result = rebuild(save)
    if verify:
        _verify(save, result)

    target_dir = os.path.dirname(os.path.abspath(target)) or "."
    if backup_dir is None:
        from .util import backup_root
        backup_dir = backup_root()
    if os.path.exists(target):
        dest = _backup_path(target, backup_dir)
        shutil.copy2(target, dest)

    os.makedirs(target_dir, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".xcomsave-", dir=target_dir)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(result)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return target


# ---------------------------------------------------------------------------
# Edit helpers (also used by the GUI)
# ---------------------------------------------------------------------------

def _check_span(save: SaveFile, offset: int, length: int):
    if offset < 0 or offset + length > len(save.uncompressed):
        raise ParseError(f"edición fuera de rango @0x{offset:x}")


def set_int(save: SaveFile, prop: Property, value: int):
    _check_span(save, prop.value_start, 4)
    value = int(value)
    save.add_patch(prop.value_start, struct.pack("<i", value))
    prop.value = value


def set_array_int(save: SaveFile, element, value: int):
    """Patch an integer element of an ArrayProperty (ArrayElement)."""
    offset = getattr(element, "offset", None)
    if offset is None:
        raise ParseError("el elemento de array no tiene desplazamiento")
    _check_span(save, offset, 4)
    value = int(value)
    save.add_patch(offset, struct.pack("<i", value))
    element.value = value


def set_float(save: SaveFile, prop: Property, value: float):
    _check_span(save, prop.value_start, 4)
    value = float(value)
    save.add_patch(prop.value_start, struct.pack("<f", value))
    prop.value = value


def set_bool(save: SaveFile, prop: Property, value: bool):
    _check_span(save, prop.value_start, 1)
    save.add_patch(prop.value_start, bytes((1 if value else 0,)))
    prop.value = bool(value)


def set_enum_number(save: SaveFile, prop: Property, number: int):
    ev = prop.enum_value
    if ev is None:
        raise ParseError("la propiedad no es un enum")
    if prop.enum_type == "None":
        _check_span(save, ev.number_offset, 1)
        save.add_patch(ev.number_offset, bytes((int(number) & 0xFF,)))
        prop.value = int(number)
    else:
        _check_span(save, ev.number_offset, 4)
        save.add_patch(ev.number_offset, struct.pack("<i", int(number)))
        ev.number = int(number)
    save.mark_dirty()


def set_enum_name_resize(save: SaveFile, prop: Property, name: str):
    """Change a named enum even when the new name has a different length.

    Serializer-based saves can rewrite the name table, so this is limited to
    strategy saves by the caller.
    """
    ev = prop.enum_value
    if ev is None:
        raise ParseError("la propiedad no es un enum con nombre")
    if save.tactical:
        raise ParseError(i18n.tr(
            "En una partida táctica los textos deben conservar la misma longitud "
            "para no romper la sección de datos que conservamos."
        ))
    ev.name = name
    prop.value = name
    save.rebuild_needed = True
    save.mark_dirty()


def set_enum_name(save: SaveFile, prop: Property, name: str):
    ev = prop.enum_value
    if ev is None or prop.enum_type == "None":
        raise ParseError("este enum no tiene nombre editable")
    raw = name.encode("latin-1", "replace")
    start = ev.name_offset
    old_len = struct.unpack_from("<i", save.uncompressed, start)[0]
    if old_len != len(raw) + 1:
        raise ParseError(
            "para cambiar un enum el nombre debe conservar la misma longitud"
        )
    _check_span(save, start, 4 + old_len)
    save.add_patch(start, struct.pack("<i", old_len) + raw + b"\x00")
    ev.name = name
    prop.value = name
    save.mark_dirty()


def set_object(save: SaveFile, prop: Property, actor: int):
    actor = int(actor)
    if save.version == VERSION_EU:
        _check_span(save, prop.value_start, 4)
        payload = struct.pack("<i", actor)
        prop.native = payload
    else:
        _check_span(save, prop.value_start, 8)
        payload = (struct.pack("<ii", -1, -1) if actor == -1
                   else struct.pack("<ii", actor * 2 + 1, actor * 2))
        prop.native = payload
    save.add_patch(prop.value_start, payload)
    prop.value = actor
    save.mark_dirty()


def set_name_text(save: SaveFile, prop: Property, text: str):
    """Change a NameProperty's string (same-size patch or full rebuild)."""
    old = str(prop.value or "")
    if save.tactical:
        try:
            same = len(old.encode("latin-1")) == len(text.encode("latin-1"))
        except UnicodeEncodeError:
            same = False
        if not same:
            raise ParseError(i18n.tr(
                "En una partida táctica los nombres deben conservar la longitud."
            ))
    prop.value = text
    old_len = len(old.encode("latin-1")) + 1
    try:
        raw = text.encode("latin-1")
    except UnicodeEncodeError:
        save.rebuild_needed = True
        save.mark_dirty()
        return
    if len(raw) + 1 == old_len:
        _check_span(save, prop.value_start, 4 + old_len)
        save.add_patch(prop.value_start,
                       struct.pack("<i", len(raw) + 1) + raw + b"\x00")
        save.mark_dirty()
    else:
        save.rebuild_needed = True
        save.mark_dirty()


def set_enum_text(save: SaveFile, prop: Property, text: str):
    ev = prop.enum_value
    if ev is None or prop.enum_type == "None":
        raise ParseError("este enum no tiene nombre editable")
    ev.name = text
    try:
        raw = text.encode("latin-1")
        old_len = len(ev.name.encode("latin-1")) + 1
    except UnicodeEncodeError:
        save.rebuild_needed = True
        save.mark_dirty()
        return
    # The old length is only known from the file; use the fast path when it fits.
    try:
        old_file_len = struct.unpack_from("<i", save.uncompressed, ev.name_offset)[0]
    except struct.error:
        old_file_len = -1
    if old_file_len == len(raw) + 1:
        save.add_patch(ev.name_offset,
                       struct.pack("<i", len(raw) + 1) + raw + b"\x00")
        save.mark_dirty()
    else:
        save.rebuild_needed = True
        save.mark_dirty()


def set_name_number(save: SaveFile, prop: Property, number: int):
    _check_span(save, prop.number_offset, 4)
    save.add_patch(prop.number_offset, struct.pack("<i", int(number)))
    prop.number = int(number)
    save.mark_dirty()


def set_string(save: SaveFile, xstr: XString, text: str):
    """Change a string, switching to a full rebuild when its size changes."""
    if save.tactical:
        old_len = (len(xstr.text.encode("utf-16-le")) if xstr.is_wide
                   else len(xstr.text.encode("latin-1")))
        try:
            new_len = (len(text.encode("utf-16-le")) if xstr.is_wide
                       else len(text.encode("latin-1")))
        except UnicodeEncodeError:
            new_len = -1
        if new_len != old_len:
            raise ParseError(i18n.tr(
                "En una partida táctica los textos deben conservar la misma "
                "longitud para no romper la sección de datos que conservamos."
            ))
    xstr.text = text
    if not xstr.is_wide:
        try:
            text.encode("latin-1")
        except UnicodeEncodeError:
            xstr.is_wide = True
    # Fast path: same encoded length, patch in place.
    try:
        payload = None
        if xstr.is_wide:
            encoded = text.encode("utf-16-le")
            old_char_count = -struct.unpack_from("<i", save.uncompressed, xstr.start)[0]
            if len(text) + 1 == old_char_count:
                payload = struct.pack("<i", -(len(text) + 1)) + encoded + b"\x00\x00"
        else:
            encoded = text.encode("latin-1")
            old_len = struct.unpack_from("<i", save.uncompressed, xstr.start)[0]
            if len(encoded) + 1 == old_len:
                payload = struct.pack("<i", len(encoded) + 1) + encoded + b"\x00"
        if payload is not None:
            _check_span(save, xstr.start, len(payload))
            save.add_patch(xstr.start, payload)
            save.mark_dirty()
            return
    except (UnicodeEncodeError, ParseError):
        pass
    save.rebuild_needed = True
    save.mark_dirty()


def set_number_element(save: SaveFile, element, value: int):
    _check_span(save, element.offset, 4)
    save.add_patch(element.offset, struct.pack("<i", int(value)))
    element.value = int(value)
    save.mark_dirty()


def set_object_element(save: SaveFile, element, actor: int):
    if save.version == VERSION_EU:
        _check_span(save, element.offset, 4)
        save.add_patch(element.offset, struct.pack("<i", int(actor)))
    else:
        _check_span(save, element.offset, 8)
        if actor == -1:
            save.add_patch(element.offset, struct.pack("<ii", -1, -1))
        else:
            save.add_patch(
                element.offset, struct.pack("<ii", actor * 2 + 1, actor * 2)
            )
    element.value = int(actor)
    save.mark_dirty()
