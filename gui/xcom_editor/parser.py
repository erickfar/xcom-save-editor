"""Parser for XCOM: Enemy Unknown / Enemy Within save files.

The layout mirrors the original C++ library by tracktwo, with two additions
needed by the editor:

* tactical saves are parsed instead of rejected, and
* every scalar keeps its absolute offset so the GUI can patch values in place.

Tactical saves contain a large, still only partially understood section after
the first checkpoint chunk.  We keep those bytes verbatim and write them back
unchanged, so editing the tactical chunk is safe.
"""
from __future__ import annotations

import os
import struct
from typing import List, Optional

from .binary import ParseError, Reader, UPK_MAGIC, COMPRESSED_START, crc32b
from . import i18n, lzo
from .model import (
    ActorTemplate, ArrayElement, Checkpoint, Chunk, EnumValue, Header,
    NameEntry, Property, SaveFile, VERSION_ANDROID, VERSION_EU, VERSION_EW,
    XString, prop_by_name,
)

__all__ = ["parse_save", "parse_bytes", "is_save_file", "SUPPORTED_VERSIONS"]

SUPPORTED_VERSIONS = {VERSION_EU, VERSION_EW, VERSION_ANDROID}
MAX_UNCOMPRESSED = 64 * 1024 * 1024


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

def parse_header(r: Reader, verify_crc: bool = True) -> Header:
    start = r.pos
    version = r.i32()
    if version not in SUPPORTED_VERSIONS:
        raise ParseError(i18n.tr(
            "versión de partida no soportada: 0x{version:x} "
            "(se admiten EU 0x0f y EW 0x10)", version=version
        ))
    r.version = version
    uncompressed_size = r.i32()
    game_number = r.i32()
    save_number = r.i32()
    save_description = _read_xstring(r)
    time = _read_xstring(r)
    map_command = r.string()
    tactical = bool(r.i32())
    ironman = bool(r.i32())
    autosave = bool(r.i32())
    dlc = r.string()
    language = r.string()
    crc_offset = r.pos
    compressed_crc = r.u32()

    profile_number = 0
    profile_date = None
    if version == VERSION_ANDROID:
        r.skip(12)
        profile_number = r.i32()
        profile_date = _read_xstring(r)

    header_len = struct.unpack_from("<i", r.data, 1016)[0]
    if not (0 < header_len <= 1016):
        raise ParseError(i18n.tr("longitud de cabecera inválida: {length}",
                                 length=header_len))
    hdr_crc = struct.unpack_from("<I", r.data, 1020)[0]

    if verify_crc:
        if version != VERSION_ANDROID:
            actual = crc32b(r.data[:header_len])
            if actual != hdr_crc:
                raise ParseError(i18n.tr(
                    "CRC de cabecera incorrecto (archivo 0x{expected:08x}, "
                    "calculado 0x{actual:08x})",
                    expected=hdr_crc, actual=actual,
                ))
        actual = crc32b(r.data[COMPRESSED_START:])
        if actual != compressed_crc:
            raise ParseError(i18n.tr(
                "CRC de datos incorrecto (archivo 0x{expected:08x}, "
                "calculado 0x{actual:08x})",
                expected=compressed_crc, actual=actual,
            ))

    return Header(
        version=version,
        uncompressed_size=uncompressed_size,
        game_number=game_number,
        save_number=save_number,
        save_description=save_description,
        time=time,
        map_command=map_command,
        tactical=tactical,
        ironman=ironman,
        autosave=autosave,
        dlc=dlc,
        language=language,
        compressed_crc=compressed_crc,
        crc_offset=crc_offset,
        header_len=header_len,
        profile_number=profile_number,
        profile_date=profile_date,
    )


def _read_xstring(r: Reader) -> XString:
    start = r.pos
    text, wide = r.ustring()
    return XString(text, wide, start, r.pos)


# ---------------------------------------------------------------------------
# Compression
# ---------------------------------------------------------------------------

def decompress_payload(data: bytes, version: int):
    """Return (uncompressed_bytes, block_headers)."""
    r = Reader(data, COMPRESSED_START, version, "comprimido")
    out = bytearray()
    blocks = []
    while r.pos < len(data):
        start = r.pos
        magic = r.u32()
        if magic != UPK_MAGIC:
            raise ParseError(f"bloque comprimido inválido @0x{start:x}")
        flags = r.u32()
        csize = r.i32()
        usize = r.i32()
        csize2 = r.i32()
        usize2 = r.i32()
        if csize < 0 or usize < 0 or usize > MAX_UNCOMPRESSED:
            raise ParseError(f"tamaños de bloque inválidos @0x{start:x}")
        if csize2 != csize or usize2 != usize:
            raise ParseError(f"cabecera de bloque incoherente @0x{start:x}")
        if len(out) + usize > MAX_UNCOMPRESSED:
            raise ParseError("la partida descomprimida es demasiado grande")
        comp = r.raw(csize)
        out += lzo.decompress(comp, usize)
        blocks.append((start, flags, csize, usize))
    if not blocks:
        raise ParseError("la partida no contiene datos comprimidos")
    return bytes(out), blocks


# ---------------------------------------------------------------------------
# Strings / tables
# ---------------------------------------------------------------------------

def _read_actor_table(r: Reader, version: int) -> List[str]:
    count = r.i32()
    if count < 0 or count > 2_000_000:
        raise ParseError(f"tabla de actores inválida ({count})")
    actors: List[str] = []
    if version == VERSION_EU:
        for _ in range(count):
            cls = r.string()
            inst = r.i32()
            actors.append(f"{cls}_{inst - 1}")
    else:
        if count % 2:
            raise ParseError("tabla de actores impar en una partida EW")
        for _ in range(count // 2):
            cls = r.string()
            inst = r.i32()
            package = r.string()
            sentinel = r.i32()
            if inst == 0:
                raise ParseError("entrada de actor con instancia 0")
            if sentinel != 0:
                raise ParseError("entrada de actor sin centinela 0")
            actors.append(f"{package}.{cls}_{inst - 1}")
    return actors


def _read_name_table(r: Reader) -> List[NameEntry]:
    entries: List[NameEntry] = []
    count = r.i32()
    if count < 0 or count > 100000:
        raise ParseError(f"tabla de nombres inválida ({count})")
    for _ in range(count):
        name = r.string()
        zeros = r.raw(8)
        length = r.i32()
        if length < 0 or length > 1_000_000:
            raise ParseError(f"entrada de nombre inválida ({length})")
        entries.append(NameEntry(name, zeros, r.raw(length)))
    return entries


def _read_actor_templates(r: Reader) -> List[ActorTemplate]:
    count = r.i32()
    if count < 0 or count > 100000:
        raise ParseError(f"tabla de plantillas inválida ({count})")
    templates: List[ActorTemplate] = []
    for i in range(count):
        class_path = r.string()
        # The original C++ code reads 64 bytes here, but retail saves store a
        # three byte load-parameter blob.  Try both, preferring retail layout.
        mark = r.pos
        params = r.raw(3)
        try:
            archetype = r.string()
            if not archetype:
                raise ParseError("ruta de arquetipo vacía")
        except ParseError:
            r.pos = mark
            params = r.raw(64)
            archetype = r.string()
        templates.append(ActorTemplate(class_path, params, archetype))
    return templates


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------

PROPERTY_KINDS = {
    "IntProperty", "FloatProperty", "BoolProperty", "StrProperty",
    "NameProperty", "ObjectProperty", "ByteProperty", "StructProperty",
    "ArrayProperty",
}


def _read_struct(r: Reader, p: Property):
    p.struct_name = r.string()
    inner = r.i32()
    if inner != 0:
        raise ParseError(
            f"valor interno no cero en struct {p.struct_name!r} @0x{r.pos - 4:x}"
        )
    native_sizes = {"Vector2D": 8, "Vector": 12, "Rotator": 12, "Box": 25, "Color": 4}
    if p.struct_name in native_sizes:
        p.native = r.raw(native_sizes[p.struct_name])
        p.children = []
    else:
        p.children = _read_properties(r)


def _read_array(r: Reader, p: Property, size: int):
    if size < 4:
        raise ParseError(f"array con tamaño inválido {size}")
    p.array_bound = r.i32()
    data_start = r.pos
    data_size = size - 4
    end = data_start + data_size
    if p.array_bound < 0 or p.array_bound > 2_000_000:
        raise ParseError(f"límite de array inválido {p.array_bound}")

    # Fast paths used by the original reader.
    if p.array_bound * 8 == data_size:
        p.array_kind = "objects"
        p.elements = []
        for _ in range(p.array_bound):
            off = r.pos
            a1 = r.i32()
            a2 = r.i32()
            if a1 == -1 and a2 == -1:
                value = -1
            elif a1 == a2 + 1:
                value = a1 // 2
            else:
                # Not actually object references; fall back to raw.
                r.pos = data_start
                p.array_kind = "raw"
                p.raw = r.raw(data_size)
                p.elements = []
                break
            p.elements.append(ArrayElement(off, value))
        return
    if p.array_bound * 4 == data_size:
        p.array_kind = "numbers"
        start = r.pos
        p.elements = [ArrayElement(start + 4 * i, v)
                      for i, v in enumerate(_read_ints(r, p.array_bound))]
        return

    # Slow path: sniff the first elements like the C++ reader does.
    kind = _sniff_array_kind(r, data_start, data_size)
    if kind is None:
        r.pos = data_start
        p.array_kind = "raw"
        p.raw = r.raw(data_size)
        return

    try:
        if kind == "structs":
            p.array_kind = "structs"
            p.elements = [_read_properties(r) for _ in range(p.array_bound)]
        elif kind == "strings":
            p.array_kind = "strings"
            p.elements = [_read_xstring(r) for _ in range(p.array_bound)]
        elif kind == "enums":
            p.array_kind = "enums"
            for _ in range(p.array_bound):
                noff = r.pos
                name = r.string()
                numoff = r.pos
                number = r.i32()
                p.elements.append(EnumValue(name, number, noff, numoff))
        else:
            raise ParseError(f"tipo de array desconocido: {kind}")
        if r.pos != end:
            raise ParseError(
                f"array {p.name!r} desalineado: fin 0x{r.pos:x}, esperado 0x{end:x}"
            )
    except ParseError:
        r.pos = data_start
        p.array_kind = "raw"
        p.elements = []
        p.raw = r.raw(data_size)


def _read_ints(r: Reader, count: int):
    for _ in range(count):
        yield r.i32()


def _sniff_array_kind(r: Reader, data_start: int, data_size: int):
    """Port of the original determine_array_property_kind heuristic."""
    pos = r.pos
    try:
        while True:
            try:
                text, wide = r.ustring()
            except ParseError:
                return None
            if not text:
                return None
            if text == "None":
                r.i32()
                continue
            # Try a second string: string arrays have another string next.
            mark = r.pos
            try:
                text2, _ = r.ustring()
                if text2:
                    return "strings"
            except ParseError:
                pass
            r.pos = mark
            r.i32()
            try:
                text3 = r.string()
            except ParseError:
                return None
            if text3 in PROPERTY_KINDS:
                return "structs"
            if text3:
                return "enums"
            return None
    finally:
        r.pos = pos


def _read_properties(r: Reader) -> List[Property]:
    props: List[Property] = []
    while True:
        p = _read_property(r)
        if p is None:
            break
        if p.array_index == 0:
            props.append(p)
        else:
            if (props and props[-1].kind == "StaticArrayProperty"
                    and props[-1].name == p.name):
                sa = props[-1]
                sa.children.append(p)
                sa.value_end = p.value_end
                sa.size += p.size
                p.parent = sa
            elif props and props[-1].name == p.name:
                last = props.pop()
                sa = Property(
                    name=last.name,
                    kind="StaticArrayProperty",
                    type_name="StaticArrayProperty",
                    size=last.size + p.size,
                    array_index=0,
                    start=last.start,
                    header_end=last.header_end,
                    value_start=last.value_start,
                    value_end=p.value_end,
                )
                last.parent = sa
                p.parent = sa
                sa.children = [last, p]
                props.append(sa)
            else:
                # A property with a non-zero array index whose name does not
                # match its predecessor.  Some retail saves contain these
                # (default static-array entries are omitted); keep them as
                # standalone properties so their index is preserved.
                props.append(p)
    return props


def _read_property(r: Reader) -> Optional[Property]:
    start = r.pos
    name = r.string()
    unknown = r.i32()
    if unknown != 0:
        raise ParseError(
            f"valor desconocido no cero en propiedad {name!r} @0x{r.pos - 4:x}"
        )
    if name == "None":
        return None
    type_name = r.string()
    unknown2 = r.i32()
    if unknown2 != 0:
        raise ParseError(
            f"segundo valor desconocido no cero en {name!r} @0x{r.pos - 4:x}"
        )
    size = r.i32()
    array_index = r.i32()
    header_end = r.pos
    p = Property(
        name=name, kind=type_name, type_name=type_name, size=size,
        array_index=array_index, start=start, header_end=header_end,
        value_start=header_end, value_end=header_end,
    )

    if type_name == "IntProperty":
        if size != 4:
            raise ParseError(f"IntProperty {name!r} con tamaño {size}")
        p.value = r.i32()
    elif type_name == "FloatProperty":
        p.value = r.f32()
    elif type_name == "BoolProperty":
        if size != 0:
            raise ParseError(f"BoolProperty {name!r} con tamaño {size}")
        p.value = bool(r.u8())
    elif type_name == "StrProperty":
        p.value = _read_xstring(r)
    elif type_name == "NameProperty":
        p.value = r.string()
        p.number_offset = r.pos
        p.number = r.i32()
        p.native = struct.pack("<i", p.number)
    elif type_name == "ObjectProperty":
        if r.version == VERSION_EU:
            if size != 4:
                raise ParseError(f"ObjectProperty EU {name!r} con tamaño {size}")
            p.value = r.i32()
            p.native = struct.pack("<i", p.value)
        else:
            if size != 8:
                raise ParseError(f"ObjectProperty {name!r} con tamaño {size}")
            a1 = r.i32()
            a2 = r.i32()
            if a1 == -1:
                p.value = -1
            else:
                p.value = a1 // 2
            p.native = struct.pack("<ii", a1, a2)
    elif type_name == "ByteProperty":
        p.enum_type = r.string()
        inner = r.i32()
        if inner != 0:
            raise ParseError(f"ByteProperty {name!r} con valor interno {inner}")
        if p.enum_type == "None":
            byte_offset = r.pos
            p.value = r.u8()
            p.enum_value = EnumValue("None", p.value, byte_offset, byte_offset)
            p.value_start = byte_offset
        else:
            noff = r.pos
            value = r.string()
            numoff = r.pos
            number = r.i32()
            p.value = value
            p.enum_value = EnumValue(value, number, noff, numoff)
    elif type_name == "StructProperty":
        _read_struct(r, p)
    elif type_name == "ArrayProperty":
        _read_array(r, p, size)
    else:
        raise ParseError(f"tipo de propiedad desconocido {type_name!r} @0x{start:x}")

    p.value_end = r.pos
    return p


# ---------------------------------------------------------------------------
# Checkpoints / chunks
# ---------------------------------------------------------------------------

def _read_checkpoints(r: Reader) -> List[Checkpoint]:
    count = r.i32()
    if count < 0 or count > 1000000:
        raise ParseError(f"número de checkpoints inválido ({count})")
    result: List[Checkpoint] = []
    for _ in range(count):
        start = r.pos
        name = r.string()
        instance = r.string()
        vector = (r.f32(), r.f32(), r.f32())
        rotator = (r.i32(), r.i32(), r.i32())
        cls = r.string()
        length_off = r.pos
        prop_length = r.i32()
        if prop_length < 0:
            raise ParseError(f"longitud de propiedades negativa @0x{start:x}")
        payload_start = r.pos
        props = _read_properties(r)
        used = r.pos - payload_start
        if used > prop_length:
            raise ParseError(
                f"checkpoint {name!r} se sale de su longitud "
                f"({used} > {prop_length}) @0x{start:x}"
            )
        pad_size = prop_length - used
        if pad_size:
            pad = r.raw(pad_size)
            if any(pad):
                raise ParseError(f"relleno no cero en checkpoint {name!r}")
        template_index = r.i32()
        result.append(Checkpoint(
            name=name, instance_name=instance, class_name=cls,
            vector=vector, rotator=rotator, properties=props,
            template_index=template_index, pad_size=pad_size,
            start=start, end=r.pos, prop_length_offset=length_off,
            prop_length=prop_length,
        ))
    return result


def _read_chunk(r: Reader, index: int) -> Chunk:
    start = r.pos
    unknown1 = r.i32()
    game_type = r.string()
    none = r.string()
    if none != "None":
        raise ParseError(
            f"se esperaba 'None' tras el tipo de juego @0x{r.pos - 4:x}"
        )
    unknown2 = r.i32()
    checkpoints = _read_checkpoints(r)
    name_table_length = r.i32()
    name_table = _read_name_table(r) if name_table_length > 0 else []
    class_name = r.string()
    actors = _read_actor_table(r, r.version)
    unknown3 = r.i32()
    templates = _read_actor_templates(r)
    display_name = r.string()
    map_name = r.string()
    unknown4 = r.i32()
    return Chunk(
        index=index, unknown_int1=unknown1, game_type=game_type,
        unknown_int2=unknown2, checkpoints=checkpoints,
        name_table_length=name_table_length, name_table=name_table,
        class_name=class_name, actors=actors, unknown_int3=unknown3,
        actor_templates=templates, display_name=display_name,
        map_name=map_name, unknown_int4=unknown4, start=start, end=r.pos,
    )


# ---------------------------------------------------------------------------
# Top level
# ---------------------------------------------------------------------------

def parse_bytes(data: bytes, path: str = "<memoria>", verify_crc: bool = True) -> SaveFile:
    if len(data) < COMPRESSED_START:
        raise ParseError(i18n.tr("el archivo es demasiado pequeño para ser una partida"))
    r = Reader(data, 0, 0, "cabecera")
    header = parse_header(r, verify_crc=verify_crc)
    raw, _blocks = decompress_payload(data, header.version)
    ur = Reader(raw, 0, header.version, "datos")
    actors = _read_actor_table(ur, header.version)

    chunks: List[Chunk] = []
    trailing = b""
    trailing_offset = len(raw)
    index = 0
    while ur.pos < len(raw):
        chunk_start = ur.pos
        try:
            chunk = _read_chunk(ur, index)
        except ParseError:
            if index == 0:
                raise
            # Unknown trailing data (typical in tactical saves).  Preserve it.
            ur.pos = chunk_start
            trailing_offset = chunk_start
            trailing = raw[chunk_start:]
            break
        chunks.append(chunk)
        index += 1
        if header.tactical and index == 1:
            # The first chunk is the tactical level.  Everything after it is a
            # second, still-undocumented state that we keep byte for byte.
            if ur.pos < len(raw):
                trailing_offset = ur.pos
                trailing = raw[ur.pos:]
            break
        # All-zero padding is common at the end of some saves.
        if len(raw) - ur.pos < 8 or not any(raw[ur.pos:ur.pos + 16]):
            trailing_offset = ur.pos
            trailing = raw[ur.pos:]
            break

    return SaveFile(
        path=path, original=data, header=header, global_actors=actors,
        chunks=chunks, uncompressed=raw, trailing=trailing,
        trailing_offset=trailing_offset,
    )


def parse_save(path: str, verify_crc: bool = True) -> SaveFile:
    with open(path, "rb") as fh:
        data = fh.read()
    return parse_bytes(data, path, verify_crc=verify_crc)


def is_save_file(path: str) -> bool:
    try:
        with open(path, "rb") as fh:
            head = fh.read(4)
        return len(head) == 4 and struct.unpack("<I", head)[0] in SUPPORTED_VERSIONS
    except OSError:
        return False
