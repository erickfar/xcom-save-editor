"""Equipment catalog for the soldier editor.

XCOM stores equipment as ``EItem`` ids in a fixed ``TInventory`` struct.  The
ids are not in the same order as the localisation strings, so the catalog maps
the known player-facing ranges explicitly:

* primary weapons: 2..19
* armor:           57..65 (Kevlar, Carapace, Skeleton, Titan, Archangel, Ghost,
                    Goliath, Psi)
* small items:     76..97 (medikit, stims, SCOPE, grenades, ...)

The names are read from the locally installed game; without it the UI shows
``#id`` so the editor still works.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import i18n
from .game_data import Localization

__all__ = ["ItemCatalog", "InventoryData", "EQUIP_NONE", "read_inventory"]

EQUIP_NONE = 0


@dataclass
class InventoryData:
    armor_prop: object = None
    pistol_prop: object = None
    large_props: List = field(default_factory=list)
    small_props: List = field(default_factory=list)
    custom_props: List = field(default_factory=list)
    num_large_prop: object = None
    num_small_prop: object = None
    num_custom_prop: object = None
    armor_id: int = 0
    pistol_id: int = 0
    large_ids: List[int] = field(default_factory=list)
    small_ids: List[int] = field(default_factory=list)
    custom_ids: List[int] = field(default_factory=list)
    large_count: int = 0
    small_count: int = 0
    custom_count: int = 0


def _int_value(prop) -> int:
    return int(prop.value) if prop is not None and isinstance(prop.value, int) else 0


def read_inventory(checkpoint, char_prop) -> InventoryData:
    """Read TInventory from a strategy soldier or tactical character checkpoint."""
    from .sections import _prop, _struct, _struct_prop, _static

    char = char_prop if char_prop is not None else _struct(checkpoint, "m_kChar")
    inv = _struct(char, "kInventory") if char is not None else None
    if inv is None:
        return InventoryData()
    data = InventoryData()
    data.armor_prop = _struct_prop(inv, "iArmor")
    data.pistol_prop = _struct_prop(inv, "iPistol")
    data.large_props = _static(inv, "arrLargeItems")
    data.small_props = _static(inv, "arrSmallItems")
    data.custom_props = _static(inv, "arrCustomItems")
    data.num_large_prop = _struct_prop(inv, "iNumLargeItems")
    data.num_small_prop = _struct_prop(inv, "iNumSmallItems")
    data.num_custom_prop = _struct_prop(inv, "iNumCustomItems")
    data.armor_id = _int_value(data.armor_prop)
    data.pistol_id = _int_value(data.pistol_prop)
    data.large_ids = [int(p.value) for p in data.large_props if isinstance(p.value, int)]
    data.small_ids = [int(p.value) for p in data.small_props if isinstance(p.value, int)]
    data.custom_ids = [int(p.value) for p in data.custom_props if isinstance(p.value, int)]
    data.large_count = _int_value(data.num_large_prop)
    data.small_count = _int_value(data.num_small_prop)
    data.custom_count = _int_value(data.num_custom_prop)
    return data


class ItemCatalog:
    """Player-facing equipment choices with ids and localised labels."""

    def __init__(self, loc: Optional[Localization] = None):
        self.loc = loc
        ordered = list(loc.items.items()) if loc is not None else []
        self.by_id: Dict[int, str] = {}
        self.weapons: List[Tuple[int, str]] = []
        self.pistols: List[Tuple[int, str]] = []
        self.armors: List[Tuple[int, str]] = []
        self.small_items: List[Tuple[int, str]] = []
        for index, (enum_name, label) in enumerate(ordered):
            if 1 <= index <= 17:          # Assault Rifle .. Blaster Launcher
                self._add(self.weapons, index + 2, label)
            if index in (0, 6, 11):       # Pistol, Laser Pistol, Plasma Pistol
                self._add(self.pistols, index + 2, label)
            if 39 <= index <= 47:          # ArmorKevlar .. ArmorPsi
                self._add(self.armors, index + 18, label)
            if 48 <= index <= 69:          # Medikit .. Battle Scanner
                if not any(skip in enum_name for skip in (
                    "Sectoid", "Floater", "Muton", "Cyberdisc", "Sectopod",
                    "ThinMan", "Plague", "Zombie",
                )):
                    self._add(self.small_items, index + 28, label)
        # Guarantee the most important options even without localisation.
        self._ensure(self.weapons, (3, "Assault Rifle"), (4, "Shotgun"),
                     (5, "LMG"), (6, "Sniper Rifle"), (7, "Rocket Launcher"))
        self._ensure(self.pistols, (2, "Pistol"), (8, "Laser Pistol"),
                     (13, "Plasma Pistol"))
        self._ensure(self.armors, (57, "Kevlar"), (58, "Carapace"),
                     (59, "Skeleton"), (60, "Titan"), (61, "Archangel"),
                     (62, "Ghost"), (63, "Psi"))
        self._ensure(self.small_items, (76, "Medikit"), (82, "SCOPE"),
                     (85, "Frag Grenade"), (86, "Smoke Grenade"),
                     (87, "Flashbang"))

    def _add(self, target, item_id: int, label: str):
        label = (label or "").strip()
        if not label:
            return
        if any(i == item_id for i, _ in target):
            return
        target.append((item_id, label))
        self.by_id.setdefault(item_id, label)

    def _ensure(self, target, *items):
        for item_id, label in items:
            if item_id not in self.by_id:
                target.append((item_id, label))
                self.by_id[item_id] = label

    def name(self, item_id: int) -> str:
        if item_id == EQUIP_NONE:
            return i18n.tr("Ninguno")
        return self.by_id.get(item_id, f"#{item_id}")

    @staticmethod
    def choices(items, include_none: bool = True):
        values = [i18n.tr("Ninguno")] if include_none else []
        values += [f"{label}  (#{item_id})" for item_id, label in items]
        return values

    @staticmethod
    def id_from_choice(choice: str, items) -> int:
        if not choice or choice == i18n.tr("Ninguno"):
            return EQUIP_NONE
        if "#" not in choice:
            return EQUIP_NONE
        try:
            return int(choice.rsplit("#", 1)[1].rstrip(")"))
        except ValueError:
            return EQUIP_NONE

    @staticmethod
    def choice_for(item_id: int, items) -> str:
        for iid, label in items:
            if iid == item_id:
                return f"{label}  (#{iid})"
        return i18n.tr("Ninguno") if item_id == EQUIP_NONE else f"#{item_id}"
