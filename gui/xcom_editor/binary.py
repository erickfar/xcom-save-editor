"""Low level readers/writers and checksums used by the XCOM save format."""
from __future__ import annotations

import struct
from typing import Optional

__all__ = ["ParseError", "Reader", "crc32b", "UPK_MAGIC", "COMPRESSED_START"]


class ParseError(ValueError):
    """A malformed or unsupported save file."""


UPK_MAGIC = 0x9E2A83C1
COMPRESSED_START = 1024


def _make_crc_table():
    table = []
    for i in range(256):
        c = i << 24
        for _ in range(8):
            if c & 0x80000000:
                c = ((c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
            else:
                c = (c << 1) & 0xFFFFFFFF
        table.append(c)
    return tuple(table)


_CRC_TABLE = _make_crc_table()


def crc32b(data) -> int:
    """CRC-32/MPEG-2 as used by Unreal and by the original xcomsave code."""
    c = 0xFFFFFFFF
    for x in data:
        c = ((c << 8) & 0xFFFFFFFF) ^ _CRC_TABLE[((c >> 24) ^ x) & 0xFF]
    return (~c) & 0xFFFFFFFF


class Reader:
    """Cursor over a bytes-like object with bounds checks."""

    __slots__ = ("data", "pos", "version", "label")

    def __init__(self, data, pos: int = 0, version: int = 0, label: str = ""):
        self.data = data
        self.pos = pos
        self.version = version
        self.label = label

    def remaining(self) -> int:
        return len(self.data) - self.pos

    def eof(self) -> bool:
        return self.pos >= len(self.data)

    def need(self, count: int):
        if count < 0 or self.pos + count > len(self.data):
            raise ParseError(
                f"fin de datos en {self.label or 'buffer'} @0x{self.pos:x} "
                f"(faltan {count} bytes, quedan {self.remaining()})"
            )

    def u8(self) -> int:
        self.need(1)
        v = self.data[self.pos]
        self.pos += 1
        return v

    def i8(self) -> int:
        v = self.u8()
        return v - 256 if v >= 128 else v

    def i16(self) -> int:
        self.need(2)
        v = struct.unpack_from("<h", self.data, self.pos)[0]
        self.pos += 2
        return v

    def i32(self) -> int:
        self.need(4)
        v = struct.unpack_from("<i", self.data, self.pos)[0]
        self.pos += 4
        return v

    def u32(self) -> int:
        self.need(4)
        v = struct.unpack_from("<I", self.data, self.pos)[0]
        self.pos += 4
        return v

    def f32(self) -> float:
        self.need(4)
        v = struct.unpack_from("<f", self.data, self.pos)[0]
        self.pos += 4
        return v

    def raw(self, count: int) -> bytes:
        self.need(count)
        v = bytes(self.data[self.pos:self.pos + count])
        self.pos += count
        return v

    def skip(self, count: int):
        self.need(count)
        self.pos += count

    def string(self) -> str:
        """Read a narrow (Latin-1) Unreal string, no wide strings allowed."""
        text, wide = self.ustring()
        if wide:
            raise ParseError(f"cadena UTF-16 inesperada @0x{self.pos:x}")
        return text

    def ustring(self):
        """Read a (possibly) UTF-16 Unreal string.

        Returns ``(text, is_wide)``.  The length prefix counts the terminating
        NUL.  Negative lengths mean UTF-16LE.
        """
        length = self.i32()
        if length == 0:
            return "", False
        if length < 0:
            count = -length
            self.need(2 * count)
            raw = self.data[self.pos:self.pos + 2 * count]
            self.pos += 2 * count
            text = raw.decode("utf-16-le", "replace")
            if text.endswith("\x00"):
                text = text[:-1]
            return text, True
        self.need(length)
        raw = self.data[self.pos:self.pos + length]
        self.pos += length
        if not raw or raw[-1] != 0:
            raise ParseError(
                f"cadena sin terminador NUL @0x{self.pos - length:x}"
            )
        return raw[:-1].decode("latin-1"), False


class Writer:
    """Simple little-endian writer used for header patching and tests."""

    __slots__ = ("buf",)

    def __init__(self, initial: bytes = b""):
        self.buf = bytearray(initial)

    def __len__(self):
        return len(self.buf)

    def u8(self, v: int):
        self.buf.append(v & 0xFF)

    def i16(self, v: int):
        self.buf += struct.pack("<h", v)

    def i32(self, v: int):
        self.buf += struct.pack("<i", v)

    def u32(self, v: int):
        self.buf += struct.pack("<I", v)

    def f32(self, v: float):
        self.buf += struct.pack("<f", v)

    def raw(self, data: bytes):
        self.buf += data

    def patch(self, offset: int, data: bytes):
        self.buf[offset:offset + len(data)] = data

    def bytes(self) -> bytes:
        return bytes(self.buf)


def utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2
