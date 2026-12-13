# XCOM Save Editor

**English** | [Español](README.es.md) | [Русский](README.ru.md) | [Deutsch](README.de.md) | [Polski](README.pl.md) | [Français](README.fr.md)

A graphical save editor for **XCOM: Enemy Unknown** and **XCOM: Enemy Within**
(PC). It is a fork of [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave):
the original C++ library remains as reference and the editor core plus GUI are
written in Python/Tkinter.

> Unofficial project. XCOM and its assets belong to their respective owners.
> This repository ships no game files, saves, portraits, localisation text or
> other game material.

**Repository:** <https://github.com/erickfar/xcom-save-editor>  
**Portable download:** <https://github.com/erickfar/xcom-save-editor/releases/latest>

## Status

- **Enemy Unknown (EU)**: tested with **127 local saves** (23 geoscape, 104
  tactical). The serialiser reproduces the uncompressed payload byte-for-byte
  for all 127.
- **Enemy Within (EW)**: format supported; tested with one EW tactical save.
- **Tactical (mid-mission) saves**: supported in safe mode. The first block is
  editable; the undocumented trailing section is preserved verbatim.

## Features

- **Automatic save-folder detection**, including redirected Documents folders
  (OneDrive, another drive, etc.).
- Save browser with slot, type (geoscape/tactical), **file modification date**,
  description, ironman and autosave flags. Columns are sortable with a click and
  default to newest first.
- **Soldier equipment editing** for geoscape soldiers: armor, pistol, large
  weapons and small items, with names read from the local game installation.
- **Summary** with cash, scientists, engineers, soldiers, satellites and panic.
- **Soldiers**: name, nickname, rank, class, status, base HP, aim, will, XP,
  kills and missions. The list is sorted strongest-first and hides wounded/KIA
  soldiers by default, with an option to include them. The class **ability tree
  by rank** allows one choice per rank, locks higher ranks, and can assign a
  class to a rookie.
- **Base**: only in-progress research, foundry and construction projects are
  shown; the current research is labelled **Researching** and only its hours can
  be edited, keeping dependencies and resources intact.
- **Hangar**: interceptors and Firestorms with callsign, type, status, current
  HP, assigned weapon and kills, plus a Skyranger summary. Callsign, current HP
  and weapon can be edited.
- **Tactical units**: soldiers and aliens, base/effective HP, aim, will, rank
  and XP.
- **Items**: inventory with names read from the local game and editable counts.
- **Countries**: funding, panic and satellite state.
- **Advanced**: internal save tree with search, for properties without a
  dedicated view. Includes contextual help.
- **Safe saving**: automatic backup, atomic write, CRC rebuild and re-read
  verification before replacing the file.
- Dark **Spanish/English/Russian/German/Polish/French UI** with a live
  language selector and saved preference. No third-party Python runtime
  dependencies (Tkinter only).

## Quick start

1. Extract `XCOM_Save_Editor_portable.zip` into a writable folder.
2. Run `XCOM_Save_Editor.exe`.
3. The app looks in the usual locations:
   - `Documents\My Games\XCOM - Enemy Unknown\XComGame\SaveData`
   - `Documents\My Games\XCOM - Enemy Within\XComGame\SaveData`
   - If Documents is redirected to OneDrive or another drive, the real path is
     followed.
4. Select a save, edit what you need and press **Save changes**.
5. A backup is created under `backups\<timestamp>\` before overwriting.
6. The header selector switches between **Español**, **English**, **Русский**,
   **Deutsch**, **Polski** and **Français**; the preference is saved for the next
   run.

You can also pick the folder manually with **Choose folder…**.

### Run from source

```bash
python gui/run_editor.py
```

Requirements: Python 3.9+ with Tkinter (bundled with the official Windows
installer). No packages are needed to run the GUI.

Optional:

```bash
python gui/run_editor.py --tab Soldiers "C:\path\to\SaveData\save10"
```

## Tactical saves

The tactical format was never fully documented by the original project. This
editor found that:

- a large undocumented state section follows the first checkpoint block (often
  hundreds of KB or several MB);
- actor templates store **3 bytes** of load parameters, not the 64 bytes assumed
  by the upstream C++ reader;
- the first block can be read and edited safely.

For safety:

- the unknown section is preserved **byte-for-byte**;
- numeric edits (HP, aim, XP, counts, etc.) do not change the block size and are
  the recommended ones;
- strings in a tactical save must keep their length; the editor warns and blocks
  a length change;
- always test an edited tactical save on a copy first.

## Build

### Executable

```bash
python build_exe.py
```

Produces `dist/XCOM_Save_Editor/` and
`dist/XCOM_Save_Editor_portable.zip`. Requires PyInstaller:

```bash
python -m pip install pyinstaller
```

The executable is unsigned. Windows SmartScreen or an antivirus may ask for
confirmation the first time. If you prefer to avoid that, run from source or
build your own copy.

### Native LZO helper

LZO compression is handled by `gui/native/xcom_lzo.dll`, built from minilzo (the
same library used by xcomsave). To rebuild it on Windows with Visual Studio:

```bat
cd gui\native
build_native.bat
```

The source (`xcom_lzo.c`) and the original project licence are included.

## Structure

```
XCOM Save Editor/
├── gui/
│   ├── run_editor.py          launcher
│   ├── assets/                application icon
│   ├── native/                LZO helper and its source
│   └── xcom_editor/
│       ├── app.py             main window
│       ├── base_data.py       research, foundry and construction
│       ├── dialogs.py         editing dialogs
│       ├── equipment.py       soldier equipment catalog
│       ├── hangar_data.py     aircraft and Skyranger data
│       ├── perks.py           class ability trees
│       ├── parser.py          save reader
│       ├── model.py           data model
│       ├── serializer.py      full model writer
│       ├── saver.py           patching, compression, CRC and saving
│       ├── sections.py        high-level views
│       ├── paths.py           folder detection
│       ├── game_data.py       names read from the game (optional)
│       └── theme.py           visual theme
├── tests/                     core tests
├── docs/                      technical and legal documentation
├── xcom2json.cpp, xcomreader.cpp, xcomwriter.cpp, …
│                              original C++ code from the fork (reference)
└── build_exe.py               PyInstaller packaging
```

## Tests

```bash
python tests/test_core.py -v
```

Synthetic tests run on any machine. Real-save tests run when the save folder
exists (or `XCOM_SAVE_DIR` is set).

## Limitations

- No support for **XCOM 2** or **War of the Chosen** (different format).
- The unknown tactical section is preserved, not edited.
- Item names are not bundled: they are read from the local game installation
  when available. Without the game, identifiers are shown.
- The equipment catalog was calibrated with Enemy Unknown saves. In Enemy Within
  some item ids may differ.
- Alien unit names come from the class identifier stored in the save, not from
  game text.

## Support

This editor is free software and will remain free. If it is useful to you, you
can support its development with an optional PayPal donation:

<https://www.paypal.com/donate/?hosted_button_id=A3CCNXTVYHUR2>

Donations are voluntary and do not unlock features. They help fund maintenance,
new editor improvements and other tools.

## Credits and licence

- [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave) and contributors:
  format, original C++ reader/writer and JSON utilities.
- minilzo (Markus Oberhumer) for LZO compression.
- Python core and GUI by this fork.

Distributed under **GPL-2.0** (see [LICENSE](LICENSE)). No game material is
included. See [docs/AVISO-LEGAL.md](docs/AVISO-LEGAL.md).

---

[Español](README.es.md) · [Русский](README.ru.md) · [Deutsch](README.de.md) · [Polski](README.pl.md) · [Français](README.fr.md)
