"""In-memory model for an XCOM Enemy Unknown / Enemy Within save."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .binary import ParseError

VERSION_EU = 0x0F
VERSION_EW = 0x10
VERSION_ANDROID = 0x13


@dataclass
class XString:
    text: str
    is_wide: bool
    start: int = 0  # offset of the length prefix
    end: int = 0    # offset immediately after the string bytes

    @property
    def size(self) -> int:
        return self.end - self.start


@dataclass
class EnumValue:
    name: str
    number: int
    name_offset: int = 0
    number_offset: int = 0


@dataclass
class ArrayElement:
    offset: int
    value: int


@dataclass
class Property:
    name: str
    kind: str                  # IntProperty, StructProperty, StaticArrayProperty...
    type_name: str             # raw Unreal property type name
    size: int                  # serialized value size
    array_index: int
    start: int                 # property header start
    header_end: int            # value start
    value_start: int
    value_end: int
    value: object = None
    children: List["Property"] = field(default_factory=list)
    struct_name: str = ""
    native: bytes = b""
    array_kind: str = ""
    array_bound: int = 0
    elements: list = field(default_factory=list)
    raw: bytes = b""
    parent: Optional["Property"] = None
    enum_type: str = ""
    enum_value: Optional[EnumValue] = None
    number: int = 0
    number_offset: int = 0

    # ------------------------------------------------------------------ kind
    @property
    def is_scalar(self) -> bool:
        return self.kind in {
            "IntProperty", "FloatProperty", "BoolProperty", "ObjectProperty",
            "NameProperty", "ByteProperty",
        }

    @property
    def display_value(self):
        if self.kind in {"IntProperty", "FloatProperty", "BoolProperty"}:
            return self.value
        if self.kind == "ObjectProperty":
            return self.value
        if self.kind == "ByteProperty":
            if self.enum_type == "None":
                return self.value
            return self.enum_value.name if self.enum_value else self.value
        if self.kind == "NameProperty":
            return self.value
        if self.kind == "StringProperty" or self.kind == "StrProperty":
            return self.value.text if self.value else ""
        if self.kind == "StructProperty":
            return f"<{self.struct_name or 'struct'}>"
        if self.kind == "StaticArrayProperty":
            return f"[{len(self.children)}]"
        if self.kind == "ArrayProperty":
            n = len(self.elements) if self.elements else self.array_bound
            return f"[{n}] {self.array_kind}"
        return self.value


@dataclass
class Checkpoint:
    name: str
    instance_name: str
    class_name: str
    vector: Tuple[float, float, float]
    rotator: Tuple[int, int, int]
    properties: List[Property]
    template_index: int
    pad_size: int
    start: int
    end: int
    prop_length_offset: int = 0
    prop_length: int = 0


@dataclass
class NameEntry:
    name: str
    zeros: bytes
    data: bytes


@dataclass
class ActorTemplate:
    actor_class_path: str
    load_params: bytes
    archetype_path: str


@dataclass
class Chunk:
    index: int
    unknown_int1: int
    game_type: str
    unknown_int2: int
    checkpoints: List[Checkpoint]
    name_table_length: int
    name_table: List[NameEntry]
    class_name: str
    actors: List[str]
    unknown_int3: int
    actor_templates: List[ActorTemplate]
    display_name: str
    map_name: str
    unknown_int4: int
    start: int
    end: int


@dataclass
class Header:
    version: int
    uncompressed_size: int
    game_number: int
    save_number: int
    save_description: XString
    time: XString
    map_command: str
    tactical: bool
    ironman: bool
    autosave: bool
    dlc: str
    language: str
    compressed_crc: int
    crc_offset: int
    header_len: int
    profile_number: int = 0
    profile_date: Optional[XString] = None

    @property
    def game_label(self) -> str:
        if self.version == VERSION_EU:
            return "Enemy Unknown"
        if self.version == VERSION_EW:
            return "Enemy Within"
        if self.version == VERSION_ANDROID:
            return "Enemy Within (Android)"
        return f"versión 0x{self.version:x}"


@dataclass
class SaveFile:
    path: str
    original: bytes
    header: Header
    global_actors: List[str]
    chunks: List[Chunk]
    uncompressed: bytes
    trailing: bytes
    trailing_offset: int
    patches: dict = field(default_factory=dict)
    header_patches: dict = field(default_factory=dict)
    dirty: bool = False
    rebuild_needed: bool = False

    # ------------------------------------------------------------------ helpers
    @property
    def tactical(self) -> bool:
        return self.header.tactical

    @property
    def version(self) -> int:
        return self.header.version

    def checkpoints(self, chunk: int = 0) -> List[Checkpoint]:
        if chunk >= len(self.chunks):
            return []
        return self.chunks[chunk].checkpoints

    def find(self, class_name: str, index: int = 0) -> Optional[Checkpoint]:
        """Find the n-th checkpoint whose class name matches exactly."""
        wanted = class_name.lower()
        n = 0
        for chk in self.checkpoints():
            if chk.class_name.lower() == wanted:
                if n == index:
                    return chk
                n += 1
        return None

    def find_all(self, class_name: str) -> List[Checkpoint]:
        wanted = class_name.lower()
        return [c for c in self.checkpoints() if c.class_name.lower() == wanted]

    def find_by_instance(self, instance_name: str) -> Optional[Checkpoint]:
        for chk in self.checkpoints():
            if chk.instance_name == instance_name:
                return chk
        return None

    # ------------------------------------------------------------------ editing
    def add_patch(self, offset: int, data: bytes):
        self.patches[offset] = bytes(data)
        self.dirty = True

    def mark_dirty(self):
        self.dirty = True

    def resolve_actor(self, actor_id: int) -> Optional[str]:
        if 0 <= actor_id < len(self.global_actors):
            return self.global_actors[actor_id]
        return None


def prop_by_name(props: List[Property], name: str) -> Optional[Property]:
    for p in props:
        if p.name == name:
            return p
    return None


def props_by_name(props: List[Property], name: str) -> List[Property]:
    return [p for p in props if p.name == name]


def walk_properties(props: List[Property]):
    for p in props:
        yield p
        if p.children:
            yield from walk_properties(p.children)
        if p.kind == "ArrayProperty" and p.array_kind == "structs":
            for element in p.elements:
                yield from walk_properties(element)
