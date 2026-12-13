"""Optional game-data lookup (item/rank/class/country names).

The editor never bundles game assets.  When XCOM is installed we read the
localisation files that ship with the game; otherwise we fall back to the
identifiers stored in the save.  Reading is best-effort and fully optional.
"""
from __future__ import annotations

import os
import re
import sys
from typing import Dict, Optional

from . import i18n

__all__ = ["find_game_dir", "Localization", "RANK_FALLBACK", "CLASS_FALLBACK"]

RANK_FALLBACK = {
    0: "Recluta", 1: "Soldado", 2: "Cabo", 3: "Sargento",
    4: "Teniente", 5: "Capitán", 6: "Comandante", 7: "Coronel",
}
RANK_FALLBACK_EN = {
    0: "Rookie", 1: "Squaddie", 2: "Corporal", 3: "Sergeant",
    4: "Lieutenant", 5: "Captain", 6: "Major", 7: "Colonel",
}

CLASS_FALLBACK = {
    "eSC_None": "Sin clase",
    "eSC_Assault": "Asalto",
    "eSC_HeavyWeapons": "Pesada",
    "eSC_Support": "Apoyo",
    "eSC_Sniper": "Francotirador",
    "eSC_Psi": "Psiónico",
}
CLASS_FALLBACK_EN = {
    "eSC_None": "No class",
    "eSC_Assault": "Assault",
    "eSC_HeavyWeapons": "Heavy",
    "eSC_Support": "Support",
    "eSC_Sniper": "Sniper",
    "eSC_Psi": "Psi",
}

_COUNTRY_FALLBACK = {
    "eCountry_USA": "Estados Unidos", "eCountry_Russia": "Rusia",
    "eCountry_China": "China", "eCountry_UK": "Reino Unido",
    "eCountry_Germany": "Alemania", "eCountry_France": "Francia",
    "eCountry_Japan": "Japón", "eCountry_India": "India",
    "eCountry_Australia": "Australia", "eCountry_Italy": "Italia",
    "eCountry_Sweden": "Suecia", "eCountry_SouthKorea": "Corea del Sur",
    "eCountry_Turkey": "Turquía", "eCountry_Indonesia": "Indonesia",
    "eCountry_Spain": "España", "eCountry_Pakistan": "Pakistán",
    "eCountry_Canada": "Canadá", "eCountry_Iran": "Irán",
    "eCountry_Israel": "Israel", "eCountry_Egypt": "Egipto",
    "eCountry_Brazil": "Brasil", "eCountry_Argentina": "Argentina",
    "eCountry_Mexico": "México", "eCountry_SouthAfrica": "Sudáfrica",
    "eCountry_Nigeria": "Nigeria",
}
_COUNTRY_FALLBACK_EN = {
    "eCountry_USA": "United States", "eCountry_Russia": "Russia",
    "eCountry_China": "China", "eCountry_UK": "United Kingdom",
    "eCountry_Germany": "Germany", "eCountry_France": "France",
    "eCountry_Japan": "Japan", "eCountry_India": "India",
    "eCountry_Australia": "Australia", "eCountry_Italy": "Italy",
    "eCountry_Sweden": "Sweden", "eCountry_SouthKorea": "South Korea",
    "eCountry_Turkey": "Turkey", "eCountry_Indonesia": "Indonesia",
    "eCountry_Spain": "Spain", "eCountry_Pakistan": "Pakistan",
    "eCountry_Canada": "Canada", "eCountry_Iran": "Iran",
    "eCountry_Israel": "Israel", "eCountry_Egypt": "Egypt",
    "eCountry_Brazil": "Brazil", "eCountry_Argentina": "Argentina",
    "eCountry_Mexico": "Mexico", "eCountry_SouthAfrica": "South Africa",
    "eCountry_Nigeria": "Nigeria",
}

_game_dir_cache = None
_game_dir_done = False


def _steam_roots():
    roots = []
    if sys.platform == "win32":
        try:
            import winreg
            for hive, key in (
                (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
            ):
                try:
                    with winreg.OpenKey(hive, key) as k:
                        for name in ("SteamPath", "InstallPath"):
                            try:
                                value, _ = winreg.QueryValueEx(k, name)
                                if value:
                                    roots.append(value)
                            except OSError:
                                pass
                except OSError:
                    pass
        except Exception:
            pass
        for env in ("ProgramFiles(x86)", "ProgramFiles"):
            base = os.environ.get(env)
            if base:
                roots.append(os.path.join(base, "Steam"))
    roots.append(os.path.expanduser("~/.local/share/Steam"))
    roots.append(os.path.expanduser("~/.steam/steam"))
    return roots


def _library_folders(steam_root: str):
    vdf = os.path.join(steam_root, "steamapps", "libraryfolders.vdf")
    if not os.path.isfile(vdf):
        return []
    try:
        text = open(vdf, "r", encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    paths = re.findall(r'"path"\s*"([^"]+)"', text)
    return [p.replace("\\\\", "\\") for p in paths]


def _game_candidates(root: str):
    common = os.path.join(root, "steamapps", "common")
    return [
        os.path.join(common, "XCom-Enemy-Unknown"),
        os.path.join(common, "XCOM Enemy Within"),
        os.path.join(common, "XCOM - Enemy Within"),
    ]


def find_game_dir(refresh: bool = False) -> Optional[str]:
    """Best-effort detection of the XCOM installation folder."""
    global _game_dir_cache, _game_dir_done
    if _game_dir_done and not refresh:
        return _game_dir_cache
    seen = set()
    for steam in _steam_roots():
        if not steam or not os.path.isdir(steam):
            continue
        roots = [steam] + _library_folders(steam)
        for root in roots:
            for candidate in _game_candidates(root):
                key = os.path.normcase(candidate)
                if key in seen:
                    continue
                seen.add(key)
                if os.path.isfile(os.path.join(candidate, "Binaries", "Win32", "XComGame.exe")) or \
                   os.path.isdir(os.path.join(candidate, "XComGame", "Localization")):
                    _game_dir_cache = candidate
                    _game_dir_done = True
                    return candidate
    _game_dir_cache = None
    _game_dir_done = True
    return None


def _read_localization(path: str) -> str:
    try:
        raw = open(path, "rb").read()
    except OSError:
        return ""
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", "replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1", "replace")


def _parse_strings(text: str) -> Dict[str, str]:
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(";") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
            value = value[1:-1]
        value = value.replace("\\n", "\n")
        values[key.strip()] = value
    return values


class Localization:
    """Names from the installed game, with sensible Spanish fallbacks."""

    def __init__(self, language: str = "ESN", game_dir: Optional[str] = None,
                 ui_language: Optional[str] = None):
        self.language = (language or "ESN").upper()
        self.ui_language = (ui_language or i18n.LANG).lower()
        self.game_dir = game_dir or find_game_dir()
        self.items: Dict[str, str] = {}
        self.ranks: Dict[int, str] = {}
        self.classes: Dict[str, str] = {}
        self.countries: Dict[str, str] = {}
        self.perks: Dict[str, str] = {}
        self.perk_descriptions: Dict[str, str] = {}
        self.techs: Dict[str, str] = {}
        self.foundry: Dict[str, str] = {}
        self.facilities: Dict[str, str] = {}
        self.ship_types: Dict[str, str] = {}
        self.ship_weapons: Dict[str, str] = {}
        self.ship_statuses: Dict[str, str] = {}
        self._loaded = False
        self.load()

    def load(self):
        if self._loaded:
            return
        self._loaded = True
        if not self.game_dir:
            return
        loc_root = os.path.join(self.game_dir, "XComGame", "Localization")
        if not os.path.isdir(loc_root):
            return
        lang = self.language
        ui_to_game = {
            "es": "ESN", "en": "INT", "ru": "RUS",
            "de": "DEU", "pl": "POL", "fr": "FRA",
        }
        preferred = ui_to_game.get(self.ui_language, "INT")
        extensions = ["int", "esn", "deu", "fra", "ita", "rus", "pol"]
        candidates = [
            (preferred, [f"XComGame.{preferred.lower()}"] + [
                f"XComGame.{ext}" for ext in extensions
                if ext != preferred.lower()]),
        ]
        if self.ui_language in ("es", "en"):
            candidates.append((lang, ["XComGame.int", "XComGame.esn"]))
        candidates.append(("INT", ["XComGame.int"]))
        game_text = ""
        strat_text = ""
        for code, files in candidates:
            folder = os.path.join(loc_root, code)
            if not os.path.isdir(folder):
                continue
            for fname in files:
                path = os.path.join(folder, fname)
                if os.path.isfile(path):
                    game_text += "\n" + _read_localization(path)
            for ext in ("int", "esn", "fra", "deu", "ita", "rus", "pol"):
                path = os.path.join(folder, f"XComStrategyGame.{ext}")
                if os.path.isfile(path):
                    strat_text += "\n" + _read_localization(path)
            if game_text or strat_text:
                break

        for text in (game_text, strat_text):
            values = _parse_strings(text)
            for key, value in values.items():
                m = re.match(r"m_aItemNames\[(eItem_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.items[m.group(1)] = value
                    continue
                m = re.match(r"m_aRankNames\[(\d+)\]$", key)
                if m:
                    try:
                        self.ranks[int(m.group(1))] = value
                    except ValueError:
                        pass
                    continue
                m = re.match(r"SoldierClassNames\[(eSC_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.classes[m.group(1)] = value
                    continue
                m = re.match(r"CountryNames\[(eCountry_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.countries[m.group(1)] = value
                    continue
                m = re.match(r"m_strPassiveTitle\[(ePerk_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.perks[m.group(1)] = value
                    continue
                m = re.match(r"m_strPassiveTxt\[(ePerk_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.perk_descriptions[m.group(1)] = value
                    continue
                m = re.match(r"TechTypeNames\[(eTech_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.techs[m.group(1)] = value
                    continue
                m = re.match(r"FoundryTechNames\[(eFoundry_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.foundry[m.group(1)] = value
                    continue
                m = re.match(r"m_aFacilityNames\[(eFacility_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.facilities[m.group(1)] = value
                    continue
                m = re.match(r"ShipTypeNames\[(eShip_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.ship_types[m.group(1)] = value
                    continue
                m = re.match(r"ShipWeaponNames\[(eShipWeapon_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.ship_weapons[m.group(1)] = value
                    continue
                m = re.match(r"ShipStatusNames\[(eShipStatus_[A-Za-z0-9_]+)\]$", key)
                if m:
                    self.ship_statuses[m.group(1)] = value

    # ------------------------------------------------------------------ lookup
    @property
    def _en(self) -> bool:
        return self.ui_language != "es"

    def rank(self, value: int) -> str:
        fallback = RANK_FALLBACK_EN if self._en else RANK_FALLBACK
        return self.ranks.get(int(value), fallback.get(int(value), f"Rank {value}"))

    def class_name(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        fallback = CLASS_FALLBACK_EN if self._en else CLASS_FALLBACK
        return self.classes.get(enum_name, fallback.get(enum_name, enum_name))

    def country(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        fallback = _COUNTRY_FALLBACK_EN if self._en else _COUNTRY_FALLBACK
        return self.countries.get(enum_name, fallback.get(enum_name, enum_name))

    def item(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        return self.items.get(enum_name, enum_name.replace("eItem_", "").replace("_", " "))

    def perk_name(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        if enum_name in self.perks:
            return self.perks[enum_name]
        name = enum_name.replace("ePerk_", "").replace("GeneMod_", "")
        name = name.replace("_DEPRECATED", "")
        return re.sub(r"(?<!^)(?=[A-Z])", " ", name).strip()

    def perk_description(self, enum_name: str) -> str:
        text = self.perk_descriptions.get(enum_name, "")
        if not text:
            return ""
        # Game strings contain inline tags such as <XGAbility:.../>.
        text = re.sub(r"<[^>]+>", "", text)
        return re.sub(r"\s+", " ", text).strip()

    def ship_type(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        if enum_name in self.ship_types:
            return self.ship_types[enum_name]
        return re.sub(r"(?<!^)(?=[A-Z])",
                      " ", enum_name.replace("eShip_", "")).strip()

    def ship_weapon(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        if enum_name in self.ship_weapons:
            return self.ship_weapons[enum_name]
        return re.sub(r"(?<!^)(?=[A-Z])",
                      " ", enum_name.replace("eShipWeapon_", "")).strip()

    def ship_status(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        if enum_name in self.ship_statuses:
            return self.ship_statuses[enum_name]
        return re.sub(r"(?<!^)(?=[A-Z])",
                      " ", enum_name.replace("eShipStatus_", "")).strip()

    def tech_name(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        if enum_name in self.techs:
            return self.techs[enum_name]
        return re.sub(r"(?<!^)(?=[A-Z])",
                      " ", enum_name.replace("eTech_", "")).strip()

    def foundry_name(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        if enum_name in self.foundry:
            return self.foundry[enum_name]
        return re.sub(r"(?<!^)(?=[A-Z])",
                      " ", enum_name.replace("eFoundry_", "")).strip()

    def facility_name(self, enum_name: str) -> str:
        if not enum_name:
            return ""
        if enum_name in self.facilities:
            return self.facilities[enum_name]
        return re.sub(r"(?<!^)(?=[A-Z])",
                      " ", enum_name.replace("eFacility_", "")).strip()
