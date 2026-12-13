"""High level, user-facing views over the raw checkpoint/property tree."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from . import i18n
from .game_data import Localization
from .model import Checkpoint, Property, SaveFile, prop_by_name, props_by_name

__all__ = [
    "Summary", "SoldierRow", "ItemRow", "CountryRow", "UnitRow",
    "build_summary", "strategy_soldiers", "tactical_units", "storage_items",
    "countries", "soldier_power",
]




def soldier_power(row: "SoldierRow"):
    """Sort key: rank first, then equipment tier and combat stats."""
    from .equipment import read_inventory

    inventory = read_inventory(row.checkpoint, None)
    large = max(inventory.large_ids, default=0)
    small = max(inventory.small_ids, default=0)
    equipment = (inventory.armor_id * 2 + large * 10 + small * 2 +
                 inventory.pistol_id)
    return (row.rank, equipment, sum(row.stats or []), row.xp, row.kills)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _props_of(node) -> List[Property]:
    if node is None:
        return []
    if isinstance(node, Checkpoint):
        return node.properties
    return getattr(node, "children", [])


def _prop(cp, name: str) -> Optional[Property]:
    return prop_by_name(_props_of(cp), name)


def _int(cp: Optional[Checkpoint], name: str, default: int = 0) -> int:
    p = _prop(cp, name)
    return int(p.value) if p is not None and isinstance(p.value, int) else default


def _bool(cp: Optional[Checkpoint], name: str, default: bool = False) -> bool:
    p = _prop(cp, name)
    return bool(p.value) if p is not None else default


def _text(cp: Optional[Checkpoint], name: str, default: str = "") -> str:
    p = _prop(cp, name)
    if p is None or p.value is None:
        return default
    if hasattr(p.value, "text"):
        return p.value.text
    return str(p.value)


def _struct(cp: Optional[Checkpoint], name: str) -> Optional[Property]:
    p = _prop(cp, name)
    if p is not None and p.kind == "StructProperty":
        return p
    return None


def _struct_prop(struct: Optional[Property], name: str) -> Optional[Property]:
    if struct is None:
        return None
    return prop_by_name(struct.children, name)


def _struct_int(struct: Optional[Property], name: str, default: int = 0) -> int:
    p = _struct_prop(struct, name)
    return int(p.value) if p is not None and isinstance(p.value, int) else default


def _struct_text(struct: Optional[Property], name: str, default: str = "") -> str:
    p = _struct_prop(struct, name)
    if p is None or p.value is None:
        return default
    return p.value.text if hasattr(p.value, "text") else str(p.value)


def _static(cp, name: str) -> List[Property]:
    p = _prop(cp, name)
    if p is None:
        return []
    if p.kind == "StaticArrayProperty":
        return list(p.children)
    return [p]


def _static_values(cp: Optional[Checkpoint], name: str) -> List[int]:
    return [int(p.value) for p in _static(cp, name)
            if isinstance(p.value, int)]


def _enum_name(p: Optional[Property]) -> str:
    if p is None:
        return ""
    if p.kind == "ByteProperty" and p.enum_value is not None:
        return p.enum_value.name
    return str(p.value) if p.value is not None else ""


def _short_class(class_name: str) -> str:
    return class_name.rsplit(".", 1)[-1]


def _spaced(identifier: str) -> str:
    """Turn CamelCase identifiers into readable labels without game strings."""
    out = []
    for i, ch in enumerate(identifier):
        if i and ch.isupper() and not identifier[i - 1].isupper():
            out.append(" ")
        out.append(ch)
    return "".join(out)


# ---------------------------------------------------------------------------
# data classes
# ---------------------------------------------------------------------------

@dataclass
class Summary:
    cash: int = 0
    scientists: int = 0
    engineers: int = 0
    funding: int = 0
    panic_max: int = 0
    panic_avg: float = 0.0
    satellites: int = 0
    soldiers_total: int = 0
    soldiers_ready: int = 0
    soldiers_wounded: int = 0
    soldiers_kia: int = 0
    soldiers_mia: int = 0
    items_total: int = 0
    turn: int = 0
    units: int = 0
    aliens: int = 0
    tactical_soldiers: int = 0
    map_name: str = ""


@dataclass
class SoldierRow:
    checkpoint: Checkpoint
    first: str
    last: str
    nickname: str
    rank: int
    rank_name: str
    class_enum: str
    class_name: str
    xp: int
    kills: int
    missions: int
    psi_rank: int
    psi_xp: int
    psi_tested: bool
    wounded: int
    mia: bool
    kia: bool
    hp: int
    aim: int
    will: int
    stats: List[int]
    stats_props: List[Property]
    status_key: str = "active"
    unit: Optional[Checkpoint] = None
    current_stats: List[int] = field(default_factory=list)
    current_props: List[Property] = field(default_factory=list)
    # property handles used by the editor
    first_prop: Optional[Property] = None
    last_prop: Optional[Property] = None
    nick_prop: Optional[Property] = None
    rank_prop: Optional[Property] = None
    xp_prop: Optional[Property] = None
    psi_xp_prop: Optional[Property] = None
    kills_prop: Optional[Property] = None
    missions_prop: Optional[Property] = None
    psi_rank_prop: Optional[Property] = None
    psi_tested_prop: Optional[Property] = None
    low_hp_prop: Optional[Property] = None

    @property
    def status(self) -> str:
        if self.status_key == "kia":
            return i18n.tr("KIA")
        if self.status_key == "mia":
            return i18n.tr("MIA")
        if self.status_key == "wounded":
            return i18n.tr("Herido ({days} d)", days=self.wounded)
        return i18n.tr("Activo")

    @property
    def full_name(self) -> str:
        name = f"{self.first} {self.last}".strip()
        return f"{name} «{self.nickname}»" if self.nickname else name

    @property
    def is_alien(self) -> bool:
        return False


@dataclass
class UnitRow:
    unit: Checkpoint
    char: Optional[Checkpoint]
    name: str
    class_name: str
    rank: int
    rank_name: str
    hp: int
    max_hp: int
    aim: int
    will: int
    stats: List[int]
    current_stats: List[int]
    stats_props: List[Property]
    current_props: List[Property]
    low_hp_prop: Optional[Property] = None
    xp_prop: Optional[Property] = None
    kills_prop: Optional[Property] = None
    is_alien: bool = False
    soldier: Optional[SoldierRow] = None


@dataclass
class ItemRow:
    index: int
    enum_name: str
    name: str
    count: int
    element: object
    archive_count: Optional[int] = None


@dataclass
class CountryRow:
    checkpoint: Checkpoint
    name: str
    enum_index: int
    funding: int
    panic: int
    satellite: bool
    funding_prop: Optional[Property] = None
    panic_prop: Optional[Property] = None
    satellite_prop: Optional[Property] = None


# ---------------------------------------------------------------------------
# strategy
# ---------------------------------------------------------------------------

def _soldier_from_checkpoint(cp: Checkpoint, loc: Localization) -> SoldierRow:
    soldier = _struct(cp, "m_kSoldier")
    char = _struct(cp, "m_kChar")
    stats_props = _static(cp, "aStats") if _prop(cp, "aStats") else []
    if not stats_props and char is not None:
        stats_props = _static(char, "aStats")
    stats = [int(p.value) for p in stats_props if isinstance(p.value, int)]

    first_p = _struct_prop(soldier, "strFirstName")
    last_p = _struct_prop(soldier, "strLastName")
    nick_p = _struct_prop(soldier, "strNickName")
    rank_p = _struct_prop(soldier, "iRank")
    xp_p = _struct_prop(soldier, "iXP")
    psi_xp_p = _struct_prop(soldier, "iPsiXP")
    kills_p = _struct_prop(soldier, "iNumKills")
    psi_rank_p = _struct_prop(soldier, "iPsiRank")
    cls_p = _struct_prop(char, "eClass")
    if cls_p is None or _enum_name(cls_p) in ("", "eSC_None"):
        kclass = _struct_prop(soldier, "kClass")
        alt = _struct_prop(kclass, "eType")
        if alt is not None:
            cls_p = alt

    rank = int(rank_p.value) if rank_p is not None else 0
    class_enum = _enum_name(cls_p)
    wounded = _int(cp, "m_iTurnsOut")
    mia = _bool(cp, "m_bMIA")
    kia = bool(_text(cp, "m_strKIAReport"))
    missions_p = _prop(cp, "m_iNumMissions")
    missions = int(missions_p.value) if missions_p is not None else 0

    if kia:
        status_key = "kia"
    elif mia:
        status_key = "mia"
    elif wounded > 0:
        status_key = "wounded"
    else:
        status_key = "active"

    return SoldierRow(
        checkpoint=cp, first=_text(soldier, "strFirstName"),
        last=_text(soldier, "strLastName"), nickname=_text(soldier, "strNickName"),
        rank=rank, rank_name=loc.rank(rank), class_enum=class_enum,
        class_name=loc.class_name(class_enum),
        xp=int(xp_p.value) if xp_p is not None else 0,
        kills=int(kills_p.value) if kills_p is not None else 0,
        missions=missions,
        psi_rank=int(psi_rank_p.value) if psi_rank_p is not None else 0,
        psi_xp=int(psi_xp_p.value) if psi_xp_p is not None else 0,
        psi_tested=_bool(cp, "m_bPsiTested"),
        wounded=wounded, mia=mia, kia=kia,
        hp=stats[0] if len(stats) > 0 else 0,
        aim=stats[1] if len(stats) > 1 else 0,
        will=stats[7] if len(stats) > 7 else 0,
        stats=stats, stats_props=stats_props, status_key=status_key,
        first_prop=first_p, last_prop=last_p, nick_prop=nick_p,
        rank_prop=rank_p, xp_prop=xp_p, psi_xp_prop=psi_xp_p,
        kills_prop=kills_p, missions_prop=missions_p,
        psi_rank_prop=psi_rank_p, psi_tested_prop=_prop(cp, "m_bPsiTested"),
    )


def strategy_soldiers(save: SaveFile, loc: Localization) -> List[SoldierRow]:
    result = []
    for cp in save.find_all("XComStrategyGame.XGStrategySoldier"):
        try:
            result.append(_soldier_from_checkpoint(cp, loc))
        except Exception:
            continue
    result.sort(key=lambda s: (s.kia, s.mia, s.last, s.first))
    return result


def storage_items(save: SaveFile, loc: Localization) -> List[ItemRow]:
    storage = save.find("XComStrategyGame.XGStorage")
    if storage is None:
        return []
    arr = _prop(storage, "m_arrItems")
    archive = _prop(storage, "m_arrItemArchives")
    names = list(loc.items.items())
    rows: List[ItemRow] = []
    if arr is None or arr.kind != "ArrayProperty":
        return rows
    archive_values = [e.value for e in archive.elements] if archive is not None and archive.kind == "ArrayProperty" else []
    for i, element in enumerate(arr.elements):
        enum_name = names[i][0] if i < len(names) else ""
        name = names[i][1] if i < len(names) else (
            enum_name.replace("eItem_", "") or i18n.tr("Objeto #{n}", n=i)
        )
        if not enum_name:
            enum_name = f"eItem_{i}"
        rows.append(ItemRow(
            index=i, enum_name=enum_name, name=name, count=element.value,
            element=element,
            archive_count=archive_values[i] if i < len(archive_values) else None,
        ))
    return rows


def countries(save: SaveFile, loc: Localization) -> List[CountryRow]:
    rows = []
    for cp in save.find_all("XComStrategyGame.XGCountry"):
        tcountry = _struct(cp, "m_kTCountry")
        name = _struct_text(tcountry, "strName") or cp.instance_name
        enum_index = _struct_int(tcountry, "iEnum")
        funding_prop = _struct_prop(tcountry, "iFunding")
        panic_prop = _prop(cp, "m_iPanic")
        sat_prop = _prop(cp, "m_bSatellite")
        rows.append(CountryRow(
            checkpoint=cp, name=name, enum_index=enum_index,
            funding=int(funding_prop.value) if funding_prop is not None else 0,
            panic=int(panic_prop.value) if panic_prop is not None else 0,
            satellite=bool(sat_prop.value) if sat_prop is not None else False,
            funding_prop=funding_prop, panic_prop=panic_prop,
            satellite_prop=sat_prop,
        ))
    rows.sort(key=lambda r: r.name)
    return rows


def build_summary(save: SaveFile, loc: Localization) -> Summary:
    summary = Summary()
    if save.tactical:
        player = save.find("XComGame.XGPlayer")
        summary.turn = _int(player, "m_iTurn")
        units = save.find_all("XComGame.XGUnit")
        summary.units = len(units)
        for unit in units:
            char_name = ""
            p = _prop(unit, "m_kCharacter")
            if p is not None and p.value is not None and p.value >= 0:
                char_name = save.resolve_actor(p.value) or ""
            if "Soldier" in char_name:
                summary.tactical_soldiers += 1
            elif char_name:
                summary.aliens += 1
        if save.chunks:
            summary.map_name = save.chunks[0].map_name or save.chunks[0].game_type
        return summary

    hq = save.find("XComStrategyGame.XGHeadQuarters")
    summary.cash = _int(hq, "m_iCash")
    summary.scientists = _int(save.find("XComStrategyGame.XGFacility_Labs"), "m_iNumScientists")
    summary.engineers = _int(save.find("XComStrategyGame.XGFacility_Engineering"), "m_iNumEngineers")
    countries_list = countries(save, loc)
    summary.funding = sum(c.funding for c in countries_list)
    summary.satellites = sum(1 for c in countries_list if c.satellite)
    if countries_list:
        summary.panic_max = max(c.panic for c in countries_list)
        summary.panic_avg = sum(c.panic for c in countries_list) / len(countries_list)
    soldiers = strategy_soldiers(save, loc)
    summary.soldiers_total = len(soldiers)
    summary.soldiers_ready = sum(1 for s in soldiers if s.status_key == "active")
    summary.soldiers_wounded = sum(1 for s in soldiers if s.wounded > 0 and not s.kia and not s.mia)
    summary.soldiers_kia = sum(1 for s in soldiers if s.kia)
    summary.soldiers_mia = sum(1 for s in soldiers if s.mia)
    summary.items_total = sum(1 for i in storage_items(save, loc) if i.count)
    return summary


# ---------------------------------------------------------------------------
# tactical
# ---------------------------------------------------------------------------

def tactical_units(save: SaveFile, loc: Localization) -> List[UnitRow]:
    by_instance = {cp.instance_name: cp for cp in save.checkpoints()}
    rows: List[UnitRow] = []
    for unit in save.find_all("XComGame.XGUnit"):
        char = None
        p = _prop(unit, "m_kCharacter")
        if p is not None and p.value is not None and p.value >= 0:
            name = save.resolve_actor(p.value)
            if name:
                char = by_instance.get(name) or by_instance.get(name.rsplit(".", 1)[-1])
        if char is None:
            continue
        is_alien = char.class_name != "XComGame.XGCharacter_Soldier"
        soldier = None
        if is_alien:
            # Use the class identifier stored in the save (not a localised game
            # string) so we do not embed game content in the repository.
            class_name = _short_class(char.class_name)
            for prefix in ("XGCharacter_", "XG"):
                if class_name.startswith(prefix):
                    class_name = class_name[len(prefix):]
                    break
            class_name = _spaced(class_name) or _short_class(char.class_name)
            name = class_name
            rank = 0
            rank_name = ""
            xp_p = kills_p = None
            char_struct = _struct(char, "m_kChar")
            stats_props = _static(char_struct, "aStats")
        else:
            soldier = _soldier_from_checkpoint(char, loc)
            name = soldier.full_name
            class_name = soldier.class_name
            rank = soldier.rank
            rank_name = soldier.rank_name
            xp_p = soldier.xp_prop
            kills_p = soldier.kills_prop
            stats_props = soldier.stats_props
        stats = [int(x.value) for x in stats_props if isinstance(x.value, int)]
        current_props = _static(unit, "m_aCurrentStats")
        current = [int(x.value) for x in current_props if isinstance(x.value, int)]
        low_hp = _prop(unit, "m_iLowestHP")
        rows.append(UnitRow(
            unit=unit, char=char, name=name, class_name=class_name,
            rank=rank, rank_name=rank_name,
            hp=stats[0] if stats else 0,
            max_hp=current[0] if current else (stats[0] if stats else 0),
            aim=stats[1] if len(stats) > 1 else 0,
            will=stats[7] if len(stats) > 7 else 0,
            stats=stats, current_stats=current,
            stats_props=stats_props, current_props=current_props,
            low_hp_prop=low_hp, xp_prop=xp_p, kills_prop=kills_p,
            is_alien=is_alien, soldier=soldier,
        ))
    rows.sort(key=lambda r: (r.is_alien, r.name.lower()))
    return rows
