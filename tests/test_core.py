"""Core tests for the XCOM Save Editor.

The synthetic save lets the suite run on any machine.  Extra tests exercise the
real save folder when one is available (set XCOM_SAVE_DIR to override).
"""
from __future__ import annotations

import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GUI = os.path.join(os.path.dirname(HERE), "gui")
sys.path.insert(0, GUI)

from xcom_editor.binary import UPK_MAGIC, crc32b  # noqa: E402
from xcom_editor.model import (  # noqa: E402
    Checkpoint, Chunk, Header, Property, SaveFile, XString,
)
from xcom_editor.parser import parse_bytes, parse_save  # noqa: E402
from xcom_editor.saver import rebuild, save_file, set_int  # noqa: E402
from xcom_editor.serializer import encode_checkpoint, encode_chunk  # noqa: E402
from xcom_editor import lzo  # noqa: E402


def _header(compressed: bytes) -> bytes:
    from xcom_editor.serializer import encode_string
    body = bytearray()
    body += struct.pack("<i", 0x0F)          # version: Enemy Unknown
    body += struct.pack("<i", 0)             # uncompressed size
    body += struct.pack("<i", 1)             # game number
    body += struct.pack("<i", 1)             # save number
    body += encode_string("Test save")
    body += encode_string("1/1/2026 - 12:00")
    body += encode_string("open Command1?game=XComStrategyGame.XComHeadQuartersGame")
    body += struct.pack("<i", 0)             # tactical
    body += struct.pack("<i", 0)             # ironman
    body += struct.pack("<i", 0)             # autosave
    body += encode_string("")
    body += encode_string("INT")
    crc_offset = len(body)
    body += struct.pack("<I", crc32b(compressed))
    # Pad to 1016, then header length and CRC.
    body += b"\x00" * (1016 - len(body))
    hdr_len = crc_offset + 8
    body += struct.pack("<i", hdr_len)
    body += struct.pack("<I", crc32b(bytes(body[:hdr_len])))
    return bytes(body)


def make_synthetic() -> bytes:
    prop = Property(
        name="m_iTest", kind="IntProperty", type_name="IntProperty",
        size=4, array_index=0, start=0, header_end=0, value_start=0,
        value_end=0, value=7,
    )
    chk = Checkpoint(
        name="Test.TheWorld.TestActor_0", instance_name="TestActor_0",
        class_name="TestActor", vector=(0.0, 0.0, 0.0), rotator=(0, 0, 0),
        properties=[prop], template_index=0, pad_size=0, start=0, end=0,
    )
    chunk = Chunk(
        index=0, unknown_int1=5, game_type="Command1", unknown_int2=0,
        checkpoints=[chk], name_table_length=0, name_table=[],
        class_name="XComStrategyGame.XComHeadquartersGame", actors=[],
        unknown_int3=0, actor_templates=[], display_name="Test",
        map_name="TestMap", unknown_int4=0, start=0, end=0,
    )
    raw = struct.pack("<i", 0) + encode_chunk(chunk, 0x0F)
    comp = bytearray()
    pos = 0
    while pos < len(raw):
        piece = raw[pos:pos + 0x20000]
        c = lzo.compress(piece)
        comp += struct.pack("<IIIIII", UPK_MAGIC, 0x20000, len(c), len(piece),
                            len(c), len(piece)) + c
        pos += len(piece)
    return _header(bytes(comp)) + bytes(comp)


class SyntheticTests(unittest.TestCase):
    def test_roundtrip_and_edit(self):
        data = make_synthetic()
        save = parse_bytes(data)
        self.assertEqual(save.header.version, 0x0F)
        self.assertFalse(save.tactical)
        chk = save.find("TestActor")
        self.assertIsNotNone(chk)
        prop = chk.properties[0]
        self.assertEqual(prop.value, 7)
        set_int(save, prop, 42)
        rebuilt = rebuild(save)
        again = parse_bytes(rebuilt)
        self.assertEqual(again.find("TestActor").properties[0].value, 42)
        self.assertEqual(again.trailing, save.trailing)

    def test_save_file_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "save1")
            with open(target, "wb") as fh:
                fh.write(make_synthetic())
            save = parse_save(target)
            set_int(save, save.find("TestActor").properties[0], 99)
            backups = os.path.join(tmp, "backups")
            save_file(save, target=target, backup_dir=backups)
            self.assertEqual(parse_save(target).find("TestActor").properties[0].value, 99)
            self.assertTrue(os.listdir(backups))


class RealSavesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from xcom_editor.paths import documents_dir
        default = os.path.join(documents_dir(), "My Games", "XCOM - Enemy Unknown",
                               "XComGame", "SaveData")
        cls.folder = os.environ.get("XCOM_SAVE_DIR", default)
        if not os.path.isdir(cls.folder):
            raise unittest.SkipTest("no hay carpeta de partidas reales")

    def _find(self, name):
        path = os.path.join(self.folder, name)
        if not os.path.exists(path):
            self.skipTest(f"no existe {name}")
        return path

    def test_strategy_roundtrip(self):
        path = self._find("save10")
        save = parse_save(path)
        self.assertFalse(save.tactical)
        cash = save.find("XComStrategyGame.XGHeadQuarters").properties
        prop = next(p for p in cash if p.name == "m_iCash")
        old = prop.value
        set_int(save, prop, old + 1)
        again = parse_bytes(rebuild(save))
        self.assertEqual(
            next(p for p in again.find("XComStrategyGame.XGHeadQuarters").properties
                 if p.name == "m_iCash").value,
            old + 1,
        )

    def test_numeric_array_offsets(self):
        save = parse_save(self._find("save10"))
        labs = save.find("XComStrategyGame.XGFacility_Labs")
        arr = next(p for p in labs.properties if p.name == "m_arrResearched")
        for element in arr.elements:
            raw = save.uncompressed[element.offset:element.offset + 4]
            self.assertEqual(struct.unpack("<i", raw)[0], element.value)

    def test_tactical_roundtrip(self):
        path = self._find("save68")
        save = parse_save(path)
        self.assertTrue(save.tactical)
        self.assertGreater(len(save.trailing), 0)
        again = parse_bytes(rebuild(save))
        self.assertEqual(again.trailing, save.trailing)


if __name__ == "__main__":
    unittest.main(verbosity=2)
