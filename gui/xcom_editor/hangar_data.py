"""Hangar aircraft, assigned weapon and Skyranger summary."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .game_data import Localization
from .model import Checkpoint, Property
from .sections import _struct, _struct_int, _struct_prop, _prop

# The save stores ship weapons as eItem_IntWeap_*; the UI uses the ship weapon
# enum names from the game localisation.
SHIP_WEAPON_ENUM: Dict[str, str] = {
    "eItem_IntWeap_I": "eShipWeapon_Cannon",
    "eItem_IntWeap_II": "eShipWeapon_Avalanche",
    "eItem_IntWeap_III": "eShipWeapon_Laser",
    "eItem_IntWeap_IV": "eShipWeapon_Plasma",
    "eItem_IntWeap_V": "eShipWeapon_EMP",
    "eItem_IntWeap_VI": "eShipWeapon_Fusion",
}

SHIP_STATUS_ENUM: Dict[int, str] = {
    0: "eShipStatus_Ready",
    1: "eShipStatus_OnMission",
    2: "eShipStatus_Refuelling",
    3: "eShipStatus_Damaged",
    4: "eShipStatus_Repairing",
    5: "eShipStatus_Destroyed",
    6: "eShipStatus_Transfer",
    7: "eShipStatus_Rearming",
}


@dataclass
class ShipRow:
    checkpoint: Checkpoint
    callsign: str
    type_enum: str
    type_name: str
    status: int
    status_name: str
    hp: int
    max_hp: int
    speed: int
    armor: int
    weapon_enum: str
    weapon_name: str
    weapon_prop: Optional[Property] = None
    hp_prop: Optional[Property] = None
    callsign_prop: Optional[Property] = None
    kills: int = 0
    hours_down: int = 0
    home_continent: int = 0
    home_bay: int = 0
    weapon_choices: List[tuple] = field(default_factory=list)


@dataclass
class DropshipRow:
    callsign: str
    capacity: int
    missions: int
    upgrades: int
    hp: int


@dataclass
class HangarData:
    ships: List[ShipRow] = field(default_factory=list)
    dropship: Optional[DropshipRow] = None


def _find(save, short: str) -> Optional[Checkpoint]:
    for checkpoint in save.checkpoints():
        if checkpoint.class_name.rsplit(".", 1)[-1] == short:
            return checkpoint
    return None


def _clean(text: str) -> str:
    import re
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()


def read_hangar(save, loc: Optional[Localization]) -> HangarData:
    data = HangarData()
    choices = []
    for item_enum, weapon_enum in SHIP_WEAPON_ENUM.items():
        label = loc.ship_weapon(weapon_enum) if loc is not None else weapon_enum
        choices.append((item_enum, label))

    for checkpoint in save.checkpoints():
        if checkpoint.class_name.rsplit(".", 1)[-1] != "XGShip_Interceptor":
            continue
        tship = _struct(checkpoint, "m_kTShip")
        callsign_prop = _prop(checkpoint, "m_strCallsign")
        weapon_prop = _prop(checkpoint, "m_eWeapon")
        hp_prop = _prop(checkpoint, "m_iHP")
        status_prop = _prop(checkpoint, "m_iStatus")
        type_prop = _struct_prop(tship, "eType")
        type_enum = type_prop.value if type_prop is not None else ""
        weapon_enum = weapon_prop.value if weapon_prop is not None else ""
        status = int(status_prop.value) if status_prop is not None else 0
        data.ships.append(ShipRow(
            checkpoint=checkpoint,
            callsign=(callsign_prop.value.text if callsign_prop is not None
                      and hasattr(callsign_prop.value, "text") else ""),
            type_enum=type_enum,
            type_name=loc.ship_type(type_enum) if loc is not None else type_enum,
            status=status,
            status_name=_clean(loc.ship_status(SHIP_STATUS_ENUM.get(status, ""))) if loc is not None else str(status),
            hp=int(hp_prop.value) if hp_prop is not None else 0,
            max_hp=_struct_int(tship, "iHP", 0),
            speed=_struct_int(tship, "iSpeed", 0),
            armor=_struct_int(tship, "iArmor", 0),
            weapon_enum=weapon_enum,
            weapon_name=loc.ship_weapon(SHIP_WEAPON_ENUM.get(weapon_enum, "")) if loc is not None else weapon_enum,
            weapon_prop=weapon_prop,
            hp_prop=hp_prop,
            callsign_prop=callsign_prop,
            kills=int(_prop(checkpoint, "m_iConfirmedKills").value) if _prop(checkpoint, "m_iConfirmedKills") is not None else 0,
            hours_down=int(_prop(checkpoint, "m_iHoursDown").value) if _prop(checkpoint, "m_iHoursDown") is not None else 0,
            home_continent=int(_prop(checkpoint, "m_iHomeContinent").value) if _prop(checkpoint, "m_iHomeContinent") is not None else 0,
            home_bay=int(_prop(checkpoint, "m_iHomeBay").value) if _prop(checkpoint, "m_iHomeBay") is not None else 0,
            weapon_choices=choices,
        ))

    dropship = _find(save, "XGShip_Dropship")
    if dropship is not None:
        callsign = _prop(dropship, "m_strCallsign")
        capacity = _prop(dropship, "m_iCapacity")
        missions = _prop(dropship, "m_iNumMissions")
        upgrades = _prop(dropship, "m_arrUpgrades")
        hp = _prop(dropship, "m_iHP")
        data.dropship = DropshipRow(
            callsign=callsign.value.text if callsign is not None and hasattr(callsign.value, "text") else "Skyranger",
            capacity=int(capacity.value) if capacity is not None else 0,
            missions=int(missions.value) if missions is not None else 0,
            upgrades=len(upgrades.elements) if upgrades is not None and upgrades.elements else 0,
            hp=int(hp.value) if hp is not None else 0,
        )
    return data
