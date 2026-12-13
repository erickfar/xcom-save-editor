"""Soldier perks and the vanilla class trees.

``aUpgrades`` is a fixed-size array indexed by the ``EPerk`` id.  A value of 1
means the soldier has that perk.  The ids are the same in EU and EW for the
vanilla class trees; EW-only perks (gene mods, MEC, officer) are simply extra
ids that are preserved by the editor.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .model import Property

# Known vanilla EPerk ids.  Localised names are read from the game; these are
# only the internal identifiers needed to find the strings.
PERK_ENUM: Dict[int, str] = {
    2: "ePerk_PrecisionShot",
    3: "ePerk_SquadSight",
    5: "ePerk_LowProfile",
    6: "ePerk_RunAndGun",
    8: "ePerk_BattleScanner",
    9: "ePerk_DisablingShot",
    10: "ePerk_Opportunist",
    11: "ePerk_Executioner",
    13: "ePerk_DoubleTap",
    14: "ePerk_InTheZone",
    15: "ePerk_DamnGoodGround",
    16: "ePerk_SnapShot",
    17: "ePerk_WillToSurvive",
    18: "ePerk_FireRocket",
    19: "ePerk_TracerBeams",
    21: "ePerk_FocusedSuppression",
    22: "ePerk_ShredderRocket",
    23: "ePerk_RapidReaction",
    24: "ePerk_Grenadier",
    25: "ePerk_DangerZone",
    26: "ePerk_BulletSwarm",
    27: "ePerk_ExtraConditioning",
    31: "ePerk_Sprinter",
    32: "ePerk_Aggression",
    33: "ePerk_TacticalSense",
    34: "ePerk_CloseAndPersonal",
    35: "ePerk_LightningReflexes",
    36: "ePerk_RapidFire",
    37: "ePerk_Flush",
    39: "ePerk_BringEmOn",
    40: "ePerk_CloseCombatSpecialist",
    41: "ePerk_KillerInstinct",
    43: "ePerk_Resilience",
    44: "ePerk_SmokeBomb",
    47: "ePerk_CoveringFire",
    48: "ePerk_FieldMedic",
    49: "ePerk_RifleSuppression",
    51: "ePerk_CombatDrugs",
    52: "ePerk_DenseSmoke",
    53: "ePerk_DeepPockets",
    54: "ePerk_Sentinel",
    55: "ePerk_Savior",
    56: "ePerk_Revive",
    91: "ePerk_HEATAmmo",
    92: "ePerk_SmokeAndMirrors",
    93: "ePerk_Rocketeer",
    94: "ePerk_Mayhem",
    95: "ePerk_Gunslinger",
}

# Trees cross-checked against the Ufopaedia EU2012 class pages:
# https://www.ufopaedia.org/Assault_(EU2012)
# https://www.ufopaedia.org/Sniper_(EU2012)
# https://www.ufopaedia.org/Heavy_(EU2012)
# https://www.ufopaedia.org/Support_(EU2012)
# The numeric ids come from the EPerk table used by the game (Run & Gun = 6,
# Precision Shot = 2, Fire Rocket = 18, Smoke Grenade = 44).
# rank -> list of option ids.  A rank with a single option is a fixed perk.
CLASS_TREES: Dict[str, List[Tuple[int, List[int]]]] = {
    "eSC_Assault": [
        (1, [6]),
        (2, [33, 32]),
        (3, [35, 34]),
        (4, [37, 36]),
        (5, [40, 39]),
        (6, [27]),
        (7, [43, 41]),
    ],
    "eSC_Sniper": [
        (1, [2]),
        (2, [16, 3]),
        (3, [95, 15]),
        (4, [9, 8]),
        (5, [11, 10]),
        (6, [5]),
        (7, [14, 13]),
    ],
    "eSC_HeavyWeapons": [
        (1, [18]),
        (2, [26, 19]),
        (3, [22, 21]),
        (4, [91, 23]),
        (5, [24, 25]),
        (6, [17]),
        (7, [93, 94]),
    ],
    "eSC_Support": [
        (1, [44]),
        (2, [31, 47]),
        (3, [48, 92]),
        (4, [56, 49]),
        (5, [52, 51]),
        (6, [53]),
        (7, [55, 54]),
    ],
}


CLASS_CHOICES = [
    "eSC_None",
    "eSC_Assault",
    "eSC_Sniper",
    "eSC_HeavyWeapons",
    "eSC_Support",
]

CLASS_WEAPON = {
    "eSC_None": "eWP_None",
    "eSC_Assault": "eWP_Assault",
    "eSC_Sniper": "eWP_Sniper",
    "eSC_HeavyWeapons": "eWP_Heavy",
    "eSC_Support": "eWP_Support",
}


@dataclass
class PerkData:
    props: List[Property]
    selected: List[int]

    def prop_for(self, perk_id: int) -> Optional[Property]:
        if 0 <= perk_id < len(self.props):
            return self.props[perk_id]
        return None


def read_perks(checkpoint) -> PerkData:
    from .sections import _static, _struct

    char = _struct(checkpoint, "m_kChar")
    props = _static(char, "aUpgrades") if char is not None else []
    selected = [i for i, p in enumerate(props) if isinstance(p.value, int) and p.value]
    return PerkData(props=props, selected=selected)


def tree_ids(class_enum: str) -> List[int]:
    ids = []
    for _rank, choices in CLASS_TREES.get(class_enum, []):
        ids.extend(choices)
    return ids


def perk_name(loc, perk_id: int) -> str:
    enum = PERK_ENUM.get(perk_id)
    if enum is not None and loc is not None:
        name = loc.perk_name(enum)
        if name:
            return name
    return f"#{perk_id}"


def perk_description(loc, perk_id: int) -> str:
    enum = PERK_ENUM.get(perk_id)
    if enum is not None and loc is not None:
        return loc.perk_description(enum)
    return ""
