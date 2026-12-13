"""Read-only discovery plus numeric edits for research, foundry and construction.

The strategy save keeps these in the Labs/Engineering facility checkpoints and
in XGBase.  The arrays are fixed-size; this module only changes existing values,
which keeps the save length and the serializer patch path unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .game_data import Localization
from .model import Checkpoint, Property
from .sections import _enum_name, _prop, _struct, _struct_int, _struct_prop

# Vanilla ETech ids (the values stored in m_arrResearched and m_kProject.iTech).
TECH_ENUM: Dict[int, str] = {
    1: "eTech_Xenobiology", 2: "eTech_ArcThrower", 3: "eTech_BaseShard",
    4: "eTech_PsiLabs", 5: "eTech_Firestorm",
    6: "eTech_AutopsySectoidCommander", 7: "eTech_Hyperwave",
    8: "eTech_PsiLink", 9: "eTech_WeaponFragments", 10: "eTech_AlienMaterials",
    11: "eTech_Exp_Warfare", 12: "eTech_Elerium", 13: "eTech_Meld",
    14: "eTech_PsiArmor", 15: "eTech_Armor_Carapace",
    16: "eTech_Armor_Skeleton", 17: "eTech_Armor_Titan",
    18: "eTech_Armor_Ghost", 19: "eTech_Armor_ArchAngel",
    20: "eTech_LaserWeapons", 21: "eTech_PrecisionLasers",
    22: "eTech_HeavyLasers", 23: "eTech_Plasma_Pistol",
    24: "eTech_Plasma_Light", 25: "eTech_Plasma_Rifle",
    26: "eTech_Plasma_Heavy", 27: "eTech_Plasma_Sniper",
    28: "eTech_Alloy_Cannon", 29: "eTech_Plasma_Cannon",
    30: "eTech_Fusion_Launcher", 31: "eTech_BlasterLauncher",
    32: "eTech_AlienNavigation", 33: "eTech_UFOPowerSource",
    34: "eTech_EMP", 35: "eTech_InterrogateSectoid",
    36: "eTech_InterrogateFloater", 37: "eTech_InterrogateMuton",
    38: "eTech_InterrogateSectoidCommander", 39: "eTech_InterrogateBerserker",
    40: "eTech_InterrogateThinMan", 41: "eTech_InterrogateHeavyFloater",
    42: "eTech_InterrogateMutonElite", 43: "eTech_InterrogateEthereal",
    44: "eTech_AutopsySectoid", 45: "eTech_AutopsyFloater",
    46: "eTech_AutopsyThinMan", 47: "eTech_AutopsyMuton",
    48: "eTech_AutopsyCryssalid", 49: "eTech_AutopsyZombie",
    50: "eTech_AutopsyCyberdisc", 51: "eTech_AutopsyBerserker",
    52: "eTech_AutopsyHeavyFloater", 53: "eTech_AutopsyMutonElite",
    54: "eTech_AutopsyDrone", 55: "eTech_AutopsySectopod",
    56: "eTech_AutopsyEthereal", 57: "eTech_AutopsyMechtoid",
}

FOUNDRY_ENUM: Dict[int, str] = {
    1: "eFoundry_SHIV", 2: "eFoundry_AlienGrenades", 3: "eFoundry_MedikitII",
    4: "eFoundry_ArcThrowerII", 5: "eFoundry_VehicleRepair",
    6: "eFoundry_AutomatedLasers", 7: "eFoundry_AutomatedPlasma",
    8: "eFoundry_SHIV_Heal", 9: "eFoundry_CaptureDrone",
    10: "eFoundry_AmmoConservation", 11: "eFoundry_AdvancedFlight",
    12: "eFoundry_AdvancedConstruction", 13: "eFoundry_PistolI",
    14: "eFoundry_PistolII", 15: "eFoundry_PistolIII",
    16: "eFoundry_SHIVSuppression", 17: "eFoundry_StealthSatellites",
    18: "eFoundry_Scope", 19: "eFoundry_EleriumFuel",
    20: "eFoundry_MECCloseCombat", 21: "eFoundry_AdvancedServomotors",
    22: "eFoundry_ShapedArmor", 23: "eFoundry_SentinelDrone",
    24: "eFoundry_TacticalRigging",
}

FACILITY_ENUM: Dict[int, str] = {
    0: "eFacility_None", 1: "eFacility_Hangar", 2: "eFacility_MissionControl",
    3: "eFacility_Barracks", 4: "eFacility_Research",
    5: "eFacility_Engineering", 6: "eFacility_AccessLift",
    7: "eFacility_ScienceLab", 8: "eFacility_Workshop",
    9: "eFacility_SmallRadar", 10: "eFacility_Power", 11: "eFacility_Foundry",
    12: "eFacility_OTS", 13: "eFacility_AlienContain",
    14: "eFacility_LargeRadar", 15: "eFacility_ThermalPower",
    16: "eFacility_EleriumGenerator", 17: "eFacility_PsiLabs",
    18: "eFacility_HyperwaveRadar", 19: "eFacility_DeusEx",
    20: "eFacility_GreyMarket", 21: "eFacility_SitRoom",
}


@dataclass
class ResearchRow:
    tech_id: int
    name: str
    researched: bool
    current: bool
    element: object = None
    hours: int = 0
    hours_prop: Optional[Property] = None
    progress: int = 0


@dataclass
class FoundryRow:
    project_id: int
    name: str
    completed: bool
    active: bool
    history_element: object = None
    hours: int = 0
    hours_prop: Optional[Property] = None


@dataclass
class ConstructionRow:
    kind: str
    name: str
    hours: int
    hours_prop: Optional[Property] = None
    quantity: int = 0
    detail: str = ""


@dataclass
class FacilityRow:
    name: str
    x: int
    y: int


@dataclass
class BaseData:
    research: List[ResearchRow] = field(default_factory=list)
    foundry: List[FoundryRow] = field(default_factory=list)
    construction: List[ConstructionRow] = field(default_factory=list)
    facilities: List[FacilityRow] = field(default_factory=list)
    labs: Optional[Checkpoint] = None
    engineering: Optional[Checkpoint] = None


def _checkpoint(save, short: str) -> Optional[Checkpoint]:
    for checkpoint in save.checkpoints():
        if checkpoint.class_name.rsplit(".", 1)[-1] == short:
            return checkpoint
    return None


def _array(cp: Optional[Checkpoint], name: str):
    prop = _prop(cp, name) if cp is not None else None
    return prop if prop is not None and prop.kind == "ArrayProperty" else None


def _element_int(elements, index: int, default: int = 0) -> int:
    if 0 <= index < len(elements):
        value = elements[index].value
        return int(value) if isinstance(value, int) else default
    return default


def _struct_field(struct: Optional[Property], name: str) -> Optional[Property]:
    return _struct_prop(struct, name)


def tech_name(loc: Optional[Localization], tech_id: int) -> str:
    enum = TECH_ENUM.get(tech_id)
    return loc.tech_name(enum) if loc is not None and enum else f"#{tech_id}"


def foundry_name(loc: Optional[Localization], project_id: int) -> str:
    enum = FOUNDRY_ENUM.get(project_id)
    return loc.foundry_name(enum) if loc is not None and enum else f"#{project_id}"


def facility_name(loc: Optional[Localization], facility_id: int) -> str:
    enum = FACILITY_ENUM.get(facility_id)
    return loc.facility_name(enum) if loc is not None and enum else f"#{facility_id}"


def read_base(save, loc: Optional[Localization]) -> BaseData:
    data = BaseData()
    data.labs = _checkpoint(save, "XGFacility_Labs")
    data.engineering = _checkpoint(save, "XGFacility_Engineering")

    researched = _array(data.labs, "m_arrResearched")
    project = _struct(data.labs, "m_kProject") if data.labs else None
    current_id = _struct_int(project, "iTech", -1)
    hours_prop = _struct_field(project, "iActualHoursLeft")
    progress_prop = _struct_field(project, "iProgress")
    if researched is not None:
        for index, element in enumerate(researched.elements):
            tech_id = index + 1
            current = tech_id == current_id
            data.research.append(ResearchRow(
                tech_id=tech_id,
                name=tech_name(loc, tech_id),
                researched=bool(_element_int(researched.elements, index)),
                current=current,
                element=element,
                hours=int(hours_prop.value) if current and hours_prop else 0,
                hours_prop=hours_prop if current else None,
                progress=int(progress_prop.value) if current and progress_prop else 0,
            ))

    history = _array(data.engineering, "m_arrFoundryHistory")
    active_projects = _array(data.engineering, "m_arrFoundryProjects")
    active_by_id = {}
    if active_projects is not None:
        for fields in active_projects.elements:
            tech = next((f for f in fields if f.name == "eTech"), None)
            hours = next((f for f in fields if f.name == "iHoursLeft"), None)
            if tech is None or not isinstance(tech.value, int):
                continue
            active_by_id[tech.value] = hours
    count = len(history.elements) if history is not None else 0
    for index in range(max(count, max(active_by_id, default=0))):
        project_id = index + 1
        active_hours = active_by_id.get(project_id)
        data.foundry.append(FoundryRow(
            project_id=project_id,
            name=foundry_name(loc, project_id),
            completed=bool(_element_int(history.elements, index)) if history else False,
            active=active_hours is not None,
            history_element=history.elements[index] if history and index < len(history.elements) else None,
            hours=int(active_hours.value) if active_hours else 0,
            hours_prop=active_hours,
        ))

    facility_projects = _array(data.engineering, "m_arrFacilityProjects")
    if facility_projects is not None:
        for fields in facility_projects.elements:
            facility = next((f for f in fields if f.name == "eFacility"), None)
            hours = next((f for f in fields if f.name == "iHoursLeft"), None)
            if facility is None:
                continue
            enum = _enum_name(facility)
            facility_id = None
            for fid, name in FACILITY_ENUM.items():
                if name == enum:
                    facility_id = fid
                    break
            data.construction.append(ConstructionRow(
                kind="facility",
                name=facility_name(loc, facility_id) if facility_id is not None else (enum or "?"),
                hours=int(hours.value) if hours else 0,
                hours_prop=hours,
            ))
    item_projects = _array(data.engineering, "m_arrItemProjects")
    if item_projects is not None:
        for fields in item_projects.elements:
            item = next((f for f in fields if f.name == "eItem"), None)
            hours = next((f for f in fields if f.name == "iHoursLeft"), None)
            quantity = next((f for f in fields if f.name == "iQuantity"), None)
            if item is None:
                continue
            enum = _enum_name(item)
            display = loc.item(enum) if loc is not None and enum else (enum or "?")
            data.construction.append(ConstructionRow(
                kind="item",
                name=display,
                hours=int(hours.value) if hours else 0,
                hours_prop=hours,
                quantity=int(quantity.value) if quantity else 0,
                detail=enum or "",
            ))

    base = _checkpoint(save, "XGBase")
    facilities = _array(base, "m_arrFacilities")
    if facilities is not None:
        for fields in facilities.elements:
            fid = next((f for f in fields if f.name == "iFacility"), None)
            if fid is None or not isinstance(fid.value, int) or fid.value <= 0:
                continue
            x = next((f for f in fields if f.name == "X"), None)
            y = next((f for f in fields if f.name == "Y"), None)
            data.facilities.append(FacilityRow(
                name=facility_name(loc, fid.value),
                x=int(x.value) if x else 0,
                y=int(y.value) if y else 0,
            ))
    return data
