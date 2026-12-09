"""Full re-serialisation of the parsed model.

The editor normally saves with in-place byte patches (which preserves anything
we do not understand).  This module is used for edits that change lengths, such
as renaming a soldier, and as a strong round-trip test of the parser.
"""
from __future__ import annotations

import struct
from typing import List, Optional

from .binary import ParseError
from .model import (
    Checkpoint, Chunk, Property, SaveFile, XString, VERSION_EU,
)

__all__ = ["encode_string", "encode_property", "encode_checkpoint", "encode_chunk",
           "encode_raw"]


def encode_string(text: str, is_wide: bool = False) -> bytes:
    if not text:
        return struct.pack("<i", 0)
    if is_wide:
        data = text.encode("utf-16-le")
        count = len(data) // 2
        return struct.pack("<i", -(count + 1)) + data + b"\x00\x00"
    try:
        data = text.encode("latin-1")
    except UnicodeEncodeError:
        # Automatically switch to UTF-16 when the text cannot be stored as
        # Latin-1.  This is what the original library recommends.
        return encode_string(text, True)
    return struct.pack("<i", len(data) + 1) + data + b"\x00"


def _encode_xstring(xs: XString) -> bytes:
    return encode_string(xs.text, xs.is_wide)


def _encode_value(p: Property) -> bytes:
    k = p.kind
    if k == "IntProperty":
        return struct.pack("<i", int(p.value))
    if k == "FloatProperty":
        return struct.pack("<f", float(p.value))
    if k == "BoolProperty":
        return bytes((1 if p.value else 0,))
    if k == "StrProperty":
        return _encode_xstring(p.value)
    if k == "NameProperty":
        return encode_string(str(p.value)) + struct.pack("<i", int(p.number))
    if k == "ObjectProperty":
        actor = int(p.value)
        if len(p.native) == 8:
            return (struct.pack("<ii", -1, -1) if actor == -1
                    else struct.pack("<ii", actor * 2 + 1, actor * 2))
        return struct.pack("<i", actor)
    if k == "ByteProperty":
        if p.enum_type == "None":
            return encode_string("None") + struct.pack("<i", 0) + bytes((int(p.value) & 0xFF,))
        ev = p.enum_value
        return (encode_string(p.enum_type) + struct.pack("<i", 0)
                + encode_string(ev.name if ev else str(p.value))
                + struct.pack("<i", int(ev.number if ev else 0)))
    if k == "StructProperty":
        body = encode_string(p.struct_name) + struct.pack("<i", 0)
        if p.native:
            body += p.native
        else:
            body += b"".join(encode_property(c) for c in p.children)
            body += encode_string("None") + struct.pack("<i", 0)
        return body
    if k == "ArrayProperty":
        body = struct.pack("<i", int(p.array_bound))
        if p.array_kind == "objects":
            for e in p.elements:
                v = int(e.value)
                if p._ew_array if hasattr(p, "_ew_array") else False:
                    pass
                # The array kind is only produced for 8-byte entries.
                if v == -1:
                    body += struct.pack("<ii", -1, -1)
                else:
                    body += struct.pack("<ii", v * 2 + 1, v * 2)
        elif p.array_kind == "numbers":
            for e in p.elements:
                body += struct.pack("<i", int(e.value))
        elif p.array_kind == "strings":
            for e in p.elements:
                body += _encode_xstring(e)
        elif p.array_kind == "enums":
            for e in p.elements:
                body += encode_string(e.name) + struct.pack("<i", int(e.number))
        elif p.array_kind == "structs":
            for props in p.elements:
                body += b"".join(encode_property(c) for c in props)
                body += encode_string("None") + struct.pack("<i", 0)
        else:
            body += p.raw
        return body
    raise ParseError(f"no se puede serializar {k!r}")


def _value_size(p: Property, body: bytes) -> int:
    k = p.kind
    if k == "BoolProperty":
        return 0
    if k == "StructProperty":
        return len(body) - len(encode_string(p.struct_name)) - 4
    if k == "ByteProperty":
        if p.enum_type == "None":
            return 1
        return len(body) - len(encode_string(p.enum_type)) - 4
    if k == "StringProperty":
        return len(body)
    return len(body)


def encode_property(p: Property, array_index: Optional[int] = None) -> bytes:
    if p.kind == "StaticArrayProperty":
        # Preserve each element's original array index.  Retail saves may omit
        # leading default entries, so renumbering would corrupt them.
        return b"".join(encode_property(child, child.array_index) for child in p.children)
    body = _encode_value(p)
    size = _value_size(p, body)
    idx = p.array_index if array_index is None else array_index
    header = (
        encode_string(p.name) + struct.pack("<i", 0)
        + encode_string(p.type_name) + struct.pack("<i", 0)
        + struct.pack("<i", size) + struct.pack("<i", idx)
    )
    return header + body


def _encode_prop_list(props: List[Property]) -> bytes:
    return b"".join(encode_property(p) for p in props) + encode_string("None") + struct.pack("<i", 0)


def encode_checkpoint(chk: Checkpoint) -> bytes:
    body = _encode_prop_list(chk.properties)
    pad = b"\x00" * chk.pad_size
    out = (
        encode_string(chk.name) + encode_string(chk.instance_name)
        + struct.pack("<fff", *chk.vector)
        + struct.pack("<iii", *chk.rotator)
        + encode_string(chk.class_name)
        + struct.pack("<i", len(body) + len(pad))
        + body + pad
        + struct.pack("<i", chk.template_index)
    )
    return out


def _encode_actor_table(actors: List[str], version: int) -> bytes:
    if version == VERSION_EU:
        out = struct.pack("<i", len(actors))
        for name in actors:
            if "_" not in name:
                raise ParseError(f"nombre de actor inválido: {name!r}")
            cls, _, inst = name.rpartition("_")
            out += encode_string(cls) + struct.pack("<i", int(inst) + 1)
        return out
    out = struct.pack("<i", len(actors) * 2)
    for name in actors:
        if "." not in name or "_" not in name:
            raise ParseError(f"nombre de actor inválido: {name!r}")
        package, rest = name.split(".", 1)
        cls, _, inst = rest.rpartition("_")
        out += encode_string(cls) + struct.pack("<i", int(inst) + 1)
        out += encode_string(package) + struct.pack("<i", 0)
    return out


def _encode_name_table(chunk: Chunk) -> bytes:
    out = struct.pack("<i", len(chunk.name_table))
    for e in chunk.name_table:
        out += encode_string(e.name) + e.zeros + struct.pack("<i", len(e.data)) + e.data
    return out


def _encode_templates(chunk: Chunk) -> bytes:
    out = struct.pack("<i", len(chunk.actor_templates))
    for t in chunk.actor_templates:
        out += encode_string(t.actor_class_path) + t.load_params + encode_string(t.archetype_path)
    return out


def encode_chunk(chunk: Chunk, version: int) -> bytes:
    out = struct.pack("<i", chunk.unknown_int1)
    out += encode_string(chunk.game_type) + encode_string("None")
    out += struct.pack("<i", chunk.unknown_int2)
    out += struct.pack("<i", len(chunk.checkpoints))
    for chk in chunk.checkpoints:
        out += encode_checkpoint(chk)
    table = _encode_name_table(chunk)
    out += struct.pack("<i", len(table) if chunk.name_table else 0)
    if chunk.name_table:
        out += table
    out += encode_string(chunk.class_name)
    out += _encode_actor_table(chunk.actors, version)
    out += struct.pack("<i", chunk.unknown_int3)
    out += _encode_templates(chunk)
    out += encode_string(chunk.display_name) + encode_string(chunk.map_name)
    out += struct.pack("<i", chunk.unknown_int4)
    return out


def encode_raw(save: SaveFile) -> bytes:
    out = bytearray()
    out += _encode_actor_table(save.global_actors, save.version)
    for chunk in save.chunks:
        out += encode_chunk(chunk, save.version)
    out += save.trailing
    return bytes(out)
