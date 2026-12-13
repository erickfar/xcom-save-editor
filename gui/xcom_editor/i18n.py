"""Tiny translation layer.

Spanish strings are the source keys; the English table maps them to English.
Keeping the Spanish text as the key makes the code readable and avoids a second
set of identifiers for every label.
"""
from __future__ import annotations

import json
import locale
import os
import tempfile

from .locales import de, fr, pl, ru

__all__ = ["LANGUAGES", "LANG", "tr", "set_language", "load_language",
           "save_language", "language_name"]

LANGUAGES = {
    "es": "Español",
    "en": "English",
    "ru": "Русский",
    "de": "Deutsch",
    "pl": "Polski",
    "fr": "Français",
}
LANG = "es"


def language_name(code: str) -> str:
    return LANGUAGES.get(code, code)


def _settings_path() -> str:
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    folder = os.path.join(base, "XCOM Save Editor")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        folder = tempfile.gettempdir()
    return os.path.join(folder, "settings.json")


def load_language() -> str:
    code = os.environ.get("XCOM_EDITOR_LANG", "").lower()
    if code in LANGUAGES:
        return code
    try:
        with open(_settings_path(), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        code = str(data.get("language", "")).lower()
        if code in LANGUAGES:
            return code
    except (OSError, ValueError):
        pass
    try:
        system = locale.getdefaultlocale()[0] or ""
    except Exception:
        system = ""
    prefix = system.lower().replace("_", "-").split("-", 1)[0]
    return prefix if prefix in LANGUAGES else "en"


def save_language(code: str):
    try:
        path = _settings_path()
        data = {}
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError):
                data = {}
        data["language"] = code
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass


def set_language(code: str):
    global LANG
    if code in LANGUAGES:
        LANG = code


def tr(text: str, **kwargs) -> str:
    if LANG == "es":
        value = text
    else:
        english = EN.get(text, text)
        if LANG == "en":
            value = english
        else:
            value = TABLES.get(LANG, {}).get(english, english)
    if kwargs:
        try:
            value = value.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            pass
    return value


EN = {
    # Header / chrome
    "Enemy Unknown / Enemy Within · editor de partidas":
        "Enemy Unknown / Enemy Within · save editor",
    "Abrir carpeta": "Open folder",
    "Actualizar": "Refresh",
    "Acerca de": "About",
    "PARTIDAS EN": "SAVES IN",
    "Elegir carpeta…": "Choose folder…",
    "PARTIDAS": "SAVES",
    "Clic en una columna para ordenar": "Click a column to sort",
    "Nº": "No.",
    "Tipo": "Type",
    "Fecha": "Date",
    "Modificado": "Modified",
    "Descripción": "Description",
    "Selecciona una partida": "Select a save",
    "Sin cambios": "No changes",
    "● CAMBIOS SIN GUARDAR": "● UNSAVED CHANGES",
    "Guardar cambios": "Save changes",
    "Recargar partida": "Reload save",
    "Descartar": "Discard",
    "Guardar": "Save",
    "Cancelar": "Cancel",
    "Aplicar": "Apply",
    "Editar": "Edit",
    "Editar seleccionado": "Edit selected",
    "Refrescar": "Refresh",
    "Contraer todo": "Collapse all",
    "FILTRAR": "FILTER",
    "Buscar…": "Search…",

    # Tabs
    "Resumen": "Summary",
    "Soldados": "Soldiers",
    "Unidades": "Units",
    "Objetos": "Items",
    "Países": "Countries",
    "Base": "Base",
    "BASE": "BASE",
    "Hangar": "Hangar",
    "HANGAR": "HANGAR",
    "Editar nave": "Edit aircraft",
    "Indicativo": "Callsign",
    "PV actuales": "Current HP",
    "Arma": "Weapon",
    "PV máximos: {value}": "Max HP: {value}",
    "Bajas: {value}": "Kills: {value}",
    "Horas en reparación: {value}": "Hours in repair: {value}",
    "Skyranger: {missions} misiones · {upgrades} mejoras · {capacity} plazas":
        "Skyranger: {missions} missions · {upgrades} upgrades · {capacity} slots",
    "Solo se editan las naves y su arma asignada; las mejoras globales pertenecen a la forja.":
        "Only aircraft and their assigned weapon are edited here; global "
        "upgrades belong to the foundry.",
    "No hay naves en el hangar.": "There are no aircraft in the hangar.",
    "Investigación": "Research",
    "Forja": "Foundry",
    "Construcción": "Construction",
    "Tecnología": "Technology",
    "Estado": "Status",
    "Horas": "Hours",
    "Proyecto": "Project",
    "Cantidad": "Quantity",
    "Investigado": "Researched",
    "En curso": "In progress",
    "Pendiente": "Pending",
    "Completado": "Completed",
    "Disponible": "Available",
    "Instalación": "Facility",
    "Objeto": "Item",
    "Horas restantes": "Hours left",
    "Doble clic para alternar el estado o editar las horas. Los cambios se guardan con el resto de la partida.":
        "Double-click to toggle the state or edit the hours. Changes are saved "
        "with the rest of the save.",
    "Experimental: desbloquear una tecnología no añade automáticamente sus dependencias. Haz una copia antes de probar.":
        "Experimental: unlocking a technology does not automatically add its "
        "dependencies. Make a copy before testing.",
    "Los estados completados son de solo lectura para no romper dependencias. Solo se editan las horas de proyectos activos.":
        "Completed states are read-only to avoid breaking dependencies. Only "
        "the hours of active projects can be edited.",
    "Solo se muestran proyectos en curso. Los proyectos completados o pendientes no aparecen para no romper dependencias.":
        "Only in-progress projects are shown. Completed or pending projects are "
        "hidden to avoid breaking dependencies.",
    "Solo se muestran las investigaciones en curso. Doble clic para editar las horas restantes. Si la tabla está vacía, no hay ninguna investigación activa.":
        "Only current research projects are shown. Double-click to edit the "
        "remaining hours. If the table is empty, there is no active research.",
    "Solo se muestran los proyectos de forja en curso. Doble clic para editar las horas restantes. Si la tabla está vacía, no hay ningún proyecto activo.":
        "Only active foundry projects are shown. Double-click to edit the "
        "remaining hours. If the table is empty, there is no active project.",
    "Solo se muestran las construcciones en curso. Doble clic para editar las horas restantes. Si la tabla está vacía, no hay ninguna construcción activa.":
        "Only active construction projects are shown. Double-click to edit the "
        "remaining hours. If the table is empty, there is no active construction.",
    "Investigando": "Researching",
    "Incluir heridos y bajas": "Include wounded and casualties",
    "La fila «En curso» muestra las horas restantes; doble clic para cambiarlas. Las tecnologías completadas son de solo lectura.":
        "The “In progress” row shows the remaining hours; double-click to "
        "change them. Researched technologies are read-only.",
    "Solo el proyecto activo permite editar horas; el historial de proyectos completados es de solo lectura.":
        "Only the active project allows editing hours; completed project "
        "history is read-only.",
    "Solo se puede editar la investigación actual.":
        "Only the current research project can be edited.",
    "Solo se editan las horas de proyectos activos.":
        "Only the hours of active projects can be edited.",
    "Investigación: la lista muestra tecnologías investigadas, pendientes y la investigación en curso. Solo puedes editar las horas del proyecto actual; los estados completados son de solo lectura para no romper sus dependencias.\n\nForja: «Completado» indica que el proyecto está en el historial. Solo el proyecto activo permite editar las horas restantes.\n\nConstrucción: instalaciones y objetos que se están produciendo, con sus horas restantes.\n\nAdelantar las horas de un proyecto ya iniciado no inventa recursos ni salta requisitos; el juego aplica las recompensas y desbloqueos cuando el proyecto termina. Haz una copia antes de probar.":
        "Research: the list shows researched and pending technologies, plus "
        "the current project. You can only edit the current project's hours; "
        "completed states are read-only so their dependencies stay intact.\n\n"
        "Foundry: “Completed” means the project is in the history. Only the "
        "active project allows editing the remaining hours.\n\n"
        "Construction: facilities and items currently in production, with "
        "their remaining hours.\n\n"
        "Advancing the hours of a project that was already started does not "
        "invent resources or skip requirements; the game applies rewards and "
        "unlocks when the project finishes. Make a copy before testing.",
    "Esta pestaña muestra únicamente proyectos en curso; las tecnologías investigadas, las pendientes y el historial completado no se listan para no romper dependencias.\n\nInvestigación: proyecto actual y horas restantes.\n\nForja: proyectos activos y horas restantes.\n\nConstrucción: instalaciones y objetos en producción.\n\nAdelantar las horas de un proyecto ya iniciado no inventa recursos ni salta requisitos; el juego aplica las recompensas y desbloqueos cuando el proyecto termina. Haz una copia antes de probar.":
        "This tab shows only in-progress projects; researched and pending "
        "technologies and completed history are hidden to avoid breaking "
        "dependencies.\n\nResearch: current project and remaining hours.\n\n"
        "Foundry: active projects and remaining hours.\n\nConstruction: "
        "facilities and items in production.\n\nAdvancing the hours of a "
        "project that was already started does not invent resources or skip "
        "requirements; the game applies rewards and unlocks when the project "
        "finishes. Make a copy before testing.",
    "¿Qué es esto?": "What is this?",
    "Cómo funciona Base": "How the Base tab works",
    "Doble clic en una tecnología para marcarla como investigada o pendiente. La fila «En curso» muestra las horas restantes; doble clic para cambiarlas.":
        "Double-click a technology to mark it researched or pending. The "
        "“In progress” row shows the hours left; double-click to change them.",
    "Doble clic en un proyecto completado para cambiar el historial; en uno activo, edita las horas restantes.":
        "Double-click a completed project to change its history entry; on an "
        "active project, edit the remaining hours.",
    "Proyectos de instalaciones y objetos en curso. Doble clic para editar las horas restantes.":
        "Facility and item projects currently in production. Double-click to "
        "edit the remaining hours.",
    "Investigación: la lista muestra tecnologías investigadas, pendientes y la investigación en curso. Doble clic para cambiar el estado; en la investigación actual puedes editar las horas restantes.\n\nForja: «Completado» indica que el proyecto está en el historial. «En curso» muestra las horas restantes del proyecto activo.\n\nConstrucción: instalaciones y objetos que se están produciendo, con sus horas restantes.\n\nLos cambios no recalculan dependencias, recursos ni la cola de proyectos. Haz una copia de la partida antes de probar.":
        "Research: the list shows researched and pending technologies, plus the "
        "current project. Double-click to change a state; for the current "
        "project you can edit the remaining hours.\n\n"
        "Foundry: “Completed” means the project is in the history. “In "
        "progress” shows the remaining hours of the active project.\n\n"
        "Construction: facilities and items currently in production, with "
        "their remaining hours.\n\n"
        "Changes do not recalculate dependencies, resources or the project "
        "queue. Make a copy of the save before testing.",
    "Datos": "Data",
    "Avanzado": "Advanced",
    "AVANZADO": "ADVANCED",
    "BUSCAR": "SEARCH",
    "Sin resultados": "No results",
    "Esta pestaña muestra el árbol interno de la partida. Sirve para cambiar propiedades que no tienen una vista propia (investigación, instalaciones, IA, etc.). Para lo habitual usa Resumen, Soldados u Objetos. Doble clic en un valor para editarlo.":
        "This tab shows the save's internal tree. Use it to change properties "
        "that do not have a dedicated view (research, facilities, AI, etc.). "
        "For everyday edits use Summary, Soldiers or Items. Double-click a "
        "value to edit it.",
    "Registro": "Log",

    # Status / save types
    "Táctica": "Tactical",
    "Geoscape": "Geoscape",
    "Activo": "Active",
    "Herido ({days} d)": "Wounded ({days} d)",
    "KIA": "KIA",
    "MIA": "MIA",
    "Sí": "Yes",
    "No": "No",
    "Alien": "Alien",
    "XCOM": "XCOM",
    "Ironman": "Ironman",
    "Autoguardado": "Autosave",
    "Partida táctica (en misión)": "Tactical save (in mission)",
    "AUTOGUARDADO": "AUTOSAVE",
    "IRONMAN": "IRONMAN",

    # Summary
    "Dinero": "Cash",
    "Científicos": "Scientists",
    "Ingenieros": "Engineers",
    "Satélites": "Satellites",
    "Pánico máx.": "Max panic",
    "Turno": "Turn",
    "Unidades": "Units",
    "Alienígenas": "Aliens",
    "Créditos disponibles": "Available credits",
    "Personal de laboratorio": "Laboratory staff",
    "Personal de taller": "Workshop staff",
    "{ready} listos · {wounded} heridos · {kia} KIA":
        "{ready} ready · {wounded} wounded · {kia} KIA",
    "Países con satélite": "Countries with a satellite",
    "Media {avg:.1f} / 5": "Average {avg:.1f} / 5",
    "Turno actual de la misión": "Current mission turn",
    "{soldiers} soldados · {aliens} alienígenas":
        "{soldiers} soldiers · {aliens} aliens",
    "Unidades de XCOM en el mapa": "XCOM units on the map",
    "Enemigos presentes": "Enemies present",
    "Modo táctico: el editor modifica el primer bloque de la partida y conserva intacta la sección desconocida que el juego guarda después. Haz siempre una copia antes de probar cambios en una misión.":
        "Tactical mode: the editor changes the first block and preserves the "
        "unknown section the game stores afterwards. Always keep a copy before "
        "testing changes in a mission.",
    "Se preservan {size} de datos tácticos no documentados.":
        "Preserving {size} of undocumented tactical data.",
    "Los cambios se guardan en el archivo original y se crea una copia de seguridad automática.":
        "Changes are written to the original file and an automatic backup is created.",

    # Save list / info
    "Slot {slot} · {kind} · {game}": "Slot {slot} · {kind} · {game}",
    "Archivo modificado: {date}": "File modified: {date}",
    "Autoguardado": "Autosave",
    "{size} · {map}": "{size} · {map}",
    "Geoscape - {date}": "Geoscape - {date}",

    # Tables
    "Nombre": "Name",
    "Rango": "Rank",
    "Clase": "Class",
    "Estado": "Status",
    "PV": "HP",
    "PV base": "Base HP",
    "PV efectivo": "Effective HP",
    "PV base (sin armadura)": "Base HP (no armor)",
    "PV efectivos (con armadura)": "Effective HP (with armor)",
    "PV mínimo registrado": "Lowest recorded HP",
    "Estadísticas": "Stats",
    "PV base es la salud sin armadura. PV efectivos es la salud con la armadura equipada. El mínimo registrado lo usa el juego para calcular heridas, no es la vida actual.":
        "Base HP is health without armor. Effective HP is health with the "
        "equipped armor. Lowest recorded HP is used by the game to calculate "
        "injuries; it is not current health.",
    "Puntería": "Aim",
    "Voluntad": "Will",
    "Bajas": "Kills",
    "Misiones": "Missions",
    "Unidad": "Unit",
    "Bando": "Side",
    "PV máx.": "Max HP",
    "País": "Country",
    "Financiación": "Funding",
    "Pánico": "Panic",
    "Satélite": "Satellite",
    "Objeto": "Item",
    "Cantidad": "Quantity",
    "Total histórico": "Lifetime total",
    "{shown} de {total}": "{shown} of {total}",
    "{shown} objetos · {count} con existencias":
        "{shown} items · {count} in stock",
    "{n} países": "{n} countries",
    "Objeto #{n}": "Item #{n}",

    # Data tree
    "ÁRBOL DE DATOS": "DATA TREE",
    "Doble clic en un valor para editarlo": "Double-click a value to edit it",
    "Elemento": "Element",
    "Valor": "Value",
    "Offset": "Offset",
    "Bloque {n} · {game}": "Chunk {n} · {game}",
    "{n} checkpoints": "{n} checkpoints",
    "Datos tácticos desconocidos (preservados)":
        "Unknown tactical data (preserved)",
    "opaco": "opaque",
    "Array estático": "Static array",
    "struct": "struct",
    "Array": "Array",
    "referencia": "reference",
    "int": "int",
    "string": "string",
    "enum": "enum",
    "datos binarios": "binary data",
    "raw": "raw",
    "{n} props": "{n} props",
    "props": "props",

    # Dialogs / fields
    "Editar soldado": "Edit soldier",
    "Editar unidad": "Edit unit",
    "Editar objeto": "Edit item",
    "Editar país": "Edit country",
    "Editar valor": "Edit value",
    "Equipo": "Equipment",
    "Habilidades": "Abilities",
    "Clase: {class}": "Class: {class}",
    "Ninguna": "None",
    "Elige una habilidad por rango. Las habilidades adicionales se conservan.":
        "Choose one ability per rank. Additional abilities are preserved.",
    "Solo se pueden editar habilidades hasta el rango actual.":
        "Only abilities up to the current rank can be edited.",
    "Pasa el cursor sobre una habilidad para ver su descripción.":
        "Hover over an ability to see its description.",
    "Sin descripción disponible.":
        "No description available.",
    "Reiniciar árbol": "Reset tree",
    "Otras habilidades": "Other abilities",
    "Habilidades de clase y elecciones por rango. El editor no valida combinaciones; el juego puede aceptar más de una elección del mismo rango.":
        "Class abilities and choices by rank. The editor does not validate "
        "combinations; the game may accept more than one choice for the same "
        "rank.",
    "Esta clase no tiene un árbol de habilidades conocido.":
        "This class has no known ability tree.",
    "Armadura": "Armor",
    "Pistola": "Pistol",
    "Ranuras grandes": "Large slots",
    "Ranuras pequeñas": "Small slots",
    "Ranuras": "Slots",
    "Arma {n}": "Weapon {n}",
    "Objeto {n}": "Item {n}",
    "Ninguno": "None",
    "Armadura, pistola, armas y objetos. Los objetos deben existir en la partida; el editor no comprueba el inventario de la base.":
        "Armor, pistol, weapons and items. Items must exist in the save; the "
        "editor does not check the base inventory.",
    "En una partida táctica el equipo real está en los actores de arma de la misión. Aquí puedes editar estadísticas, pero no el equipo táctico.":
        "In a tactical save the real equipment lives in the mission's weapon "
        "actors. Here you can edit stats, but not tactical equipment.",
    "Editar dinero": "Edit cash",
    "Editar científicos": "Edit scientists",
    "Editar ingenieros": "Edit engineers",
    "Apodo": "Nickname",
    "Apellido": "Last name",
    "XP psiónico": "Psi XP",
    "Rango psiónico": "Psi rank",
    "Movilidad": "Mobility",
    "PV máx. (base)": "Max HP (base)",
    "PV actuales/máx.": "Current/max HP",
    "PV restantes": "Remaining HP",
    "Unidad alienígena": "Alien unit",
    "En partidas tácticas, los nombres deben conservar la longitud.":
        "In tactical saves, names must keep their length.",
    "Activado": "Enabled",
    "Pánico (0-5)": "Panic (0-5)",
    "Este valor no se puede editar directamente.":
        "This value cannot be edited directly.",
    "Introduce un número entero.": "Enter an integer.",
    "Introduce un número válido.": "Enter a valid number.",
    "El valor mínimo es {value}.": "The minimum is {value}.",
    "El valor máximo es {value}.": "The maximum is {value}.",
    "El valor debe estar entre {lo} y {hi}.":
        "The value must be between {lo} and {hi}.",
    "El pánico debe estar entre 0 y 5.": "Panic must be between 0 and 5.",
    "Cantidad fuera de rango.": "Quantity out of range.",
    "El número del enum debe ser entero.": "The enum number must be an integer.",
    "Introduce un índice de actor válido.": "Enter a valid actor index.",
    "No se pudo editar": "Could not edit",
    "No se pudo guardar": "Could not save",

    # Messages / logs
    "Detectando partidas…": "Detecting saves…",
    "Iniciando {app} {version}": "Starting {app} {version}",
    "Documentos: {path}": "Documents: {path}",
    "Juego detectado: {path}": "Game found: {path}",
    "No se detectó la instalación del juego; se usarán nombres genéricos.":
        "Game installation not found; generic names will be used.",
    "No se encontró ninguna carpeta de partidas. Usa «Elegir carpeta…».":
        "No save folder found. Use “Choose folder…”.",
    "No se encontraron carpetas de partidas conocidas.":
        "No known save folders were found.",
    "{n} partidas en {path}": "{n} saves in {path}",
    "Carpeta cargada: {path} ({n} partidas)":
        "Folder loaded: {path} ({n} saves)",
    "No se puede cargar {name}: {error}":
        "Cannot load {name}: {error}",
    "Cargando {name}…": "Loading {name}…",
    "{name} · {size} · cargado en {seconds:.2f}s":
        "{name} · {size} · loaded in {seconds:.2f}s",
    "Cargada {name}: {game}, {kind}, {actors} actores, {checkpoints} checkpoints.":
        "Loaded {name}: {game}, {kind}, {actors} actors, {checkpoints} checkpoints.",
    "Error al cargar {name}": "Error loading {name}",
    "Error al cargar {name}: {error}": "Error loading {name}: {error}",
    "No se pudo cargar la partida": "Could not load the save",
    "Cambios sin guardar": "Unsaved changes",
    "Hay cambios sin guardar. ¿Descartarlos y cargar otra partida?":
        "There are unsaved changes. Discard them and load another save?",
    "Hay cambios sin guardar. ¿Descartarlos para cambiar de idioma?":
        "There are unsaved changes. Discard them to switch language?",
    "Cambios sin guardar · pulsa «Guardar cambios» para aplicarlos":
        "Unsaved changes · press “Save changes” to apply them",
    "¿Guardar los cambios en {name}?\n\nSe creará una copia de seguridad automática.":
        "Save changes to {name}?\n\nAn automatic backup will be created.",
    "Partida táctica: se conservará intacta la sección desconocida del archivo. Prueba el resultado en el juego con una copia.":
        "Tactical save: the unknown section will be preserved. Test the result "
        "in the game using a copy.",
    "Guardado: {path}": "Saved: {path}",
    "Copia de seguridad: {path}": "Backup: {path}",
    "Cambios guardados correctamente": "Changes saved successfully",
    "La partida se guardó correctamente.\n\nSe creó una copia de seguridad en la carpeta backups.":
        "The save was written successfully.\n\nA backup was created in the "
        "backups folder.",
    "Error al guardar: {error}": "Error while saving: {error}",
    "¿Descartar todos los cambios?": "Discard all changes?",
    "Recargar": "Reload",
    "Hay cambios sin guardar. ¿Recargar desde el disco?":
        "There are unsaved changes. Reload from disk?",
    "No se pudo abrir la carpeta": "Could not open the folder",
    "Salir": "Quit",
    "Hay cambios sin guardar. ¿Salir sin guardar?":
        "There are unsaved changes. Quit without saving?",
    "No se pudo cargar la partida": "Could not load the save",

    # About
    "Editor de partidas para XCOM: Enemy Unknown / Enemy Within.\nBasado en la librería xcomsave de tracktwo (GPL-2.0).\n\nSoporta partidas de geoscape y tácticas (en misión).\nLos datos del juego se leen de la instalación local; no se incluyen.\n\nLa aplicación es gratuita. Si te resulta útil, puedes apoyar su desarrollo desde el botón «Apoyar».":
        "Save editor for XCOM: Enemy Unknown / Enemy Within.\nBased on "
        "tracktwo's xcomsave library (GPL-2.0).\n\nSupports geoscape and "
        "tactical (mid-mission) saves.\nGame data is read from the local "
        "installation; it is not bundled.\n\nThe application is free. If you "
        "find it useful, you can support its development with the “Support” button.",
    "Apoyar": "Support",
    "Apoyar el proyecto": "Support the project",
    "Donación voluntaria": "Optional donation",
    "Esta aplicación es gratuita y seguirá siendo libre. Si te resulta útil, puedes apoyar su desarrollo para seguir mejorando el editor y crear nuevas herramientas.":
        "This application is free and will remain free. If you find it useful, "
        "you can support its development so the editor keeps improving and new "
        "tools can be built.",
    "Las donaciones son opcionales y no desbloquean funciones.":
        "Donations are optional and do not unlock features.",
    "Gracias por usar el editor.": "Thank you for using the editor.",
    "Ahora no": "Not now",
    "Donar con PayPal": "Donate with PayPal",
    "No se pudo abrir PayPal": "Could not open PayPal",

    # Paths / errors
    "no parece una partida XCOM": "does not look like an XCOM save",
    "archivo demasiado pequeño": "file is too small",
    "No hay una partida seleccionada.": "No save is selected.",
    "No hay cambios que guardar.": "There are no changes to save.",
    "Esta partida no tiene dinero editable.": "This save has no editable cash.",
    "No se encontró el dinero de la base.": "Base cash was not found.",
    "No se encontraron los científicos.": "Scientists were not found.",
    "No se encontraron los ingenieros.": "Engineers were not found.",
    "En una partida táctica los textos deben conservar la misma longitud para no romper la sección de datos que conservamos.":
        "In a tactical save, strings must keep the same length so the preserved "
        "data section is not broken.",
    "En una partida táctica los nombres deben conservar la longitud.":
        "In a tactical save, names must keep their length.",
    "versión de partida no soportada: 0x{version:x} (se admiten EU 0x0f y EW 0x10)":
        "unsupported save version: 0x{version:x} (EU 0x0f and EW 0x10 are supported)",
    "longitud de cabecera inválida: {length}": "invalid header length: {length}",
    "CRC de cabecera incorrecto (archivo 0x{expected:08x}, calculado 0x{actual:08x})":
        "header CRC mismatch (file 0x{expected:08x}, computed 0x{actual:08x})",
    "CRC de datos incorrecto (archivo 0x{expected:08x}, calculado 0x{actual:08x})":
        "data CRC mismatch (file 0x{expected:08x}, computed 0x{actual:08x})",
    "el archivo es demasiado pequeño para ser una partida":
        "the file is too small to be an XCOM save",
    "la partida no contiene datos comprimidos": "the save contains no compressed data",
    "tamaños de bloque inválidos @0x{offset:x}": "invalid block sizes @0x{offset:x}",
    "bloque comprimido inválido @0x{offset:x}": "invalid compressed block @0x{offset:x}",
    "cabecera de bloque incoherente @0x{offset:x}":
        "inconsistent block header @0x{offset:x}",
    "la partida descomprimida es demasiado grande":
        "the uncompressed save is too large",
    "No se puede reconstruir una partida táctica con cambios de tamaño; usa valores del mismo tamaño.":
        "A tactical save cannot be rebuilt with size-changing edits; use "
        "same-size values.",
}

TABLES = {
    "en": EN,
    "ru": ru.TABLE,
    "de": de.TABLE,
    "pl": pl.TABLE,
    "fr": fr.TABLE,
}
