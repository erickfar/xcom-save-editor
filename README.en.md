# XCOM Save Editor

A graphical save editor for **XCOM: Enemy Unknown** and **XCOM: Enemy Within**
(PC). It is a fork of [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave):
the C++ library remains as reference and the editor core plus GUI are written in
Python/Tkinter.

> Unofficial project. XCOM and its assets belong to their respective owners.
> This repository ships no game files, saves, portraits, localisation text or
> other game material.

## Status

- **Enemy Unknown (EU)**: tested with **127 local saves** (23 geoscape, 104
  tactical). The serialiser reproduces the uncompressed payload byte-for-byte
  for all 127.
- **Enemy Within (EW)**: format supported; tested with one EW tactical save.
- **Tactical (mid-mission) saves**: supported in safe mode. The first block is
  editable; the undocumented trailing section is preserved verbatim.

## Features

- Automatic save-folder detection, including redirected Documents folders.
- Save browser with slot, type, date, description, ironman and autosave flags.
- Summary: cash, scientists, engineers, soldiers, satellites and panic.
- Soldiers: name, nickname, rank, class, status, HP, aim, will, XP, kills and
  missions.
- Tactical units: soldiers and aliens, base/current HP, aim, will, rank, XP.
- Items: inventory names read from the local game installation; editable counts.
- Countries: funding, panic and satellite state.
- Data tree: browse and edit every property in the save (ints, floats, bools,
  strings, enums, references, arrays).
- Safe saving: automatic backup, atomic write, CRC rebuild and re-read
  verification before replacing the file.
- Dark **Spanish/English UI** with a live language selector and saved
  preference; no third-party Python runtime dependencies (Tkinter only).

## Quick start

1. Extract `XCOM_Save_Editor_portable.zip` into a writable folder.
2. Run `XCOM_Save_Editor.exe`.
3. The app looks in the usual locations:
   - `Documents\My Games\XCOM - Enemy Unknown\XComGame\SaveData`
   - `Documents\My Games\XCOM - Enemy Within\XComGame\SaveData`
4. Select a save, edit, press **Guardar cambios**.
5. A backup is created under `backups\<timestamp>\` before overwriting.

### Run from source

```bash
python gui/run_editor.py
```

Python 3.9+ with Tkinter is enough. No packages are needed to run the GUI.

## Tactical saves

The tactical format was never fully documented by the original project. This
editor found that:

- a large undocumented state section follows the first checkpoint block;
- actor templates store **3 bytes** of load parameters, not the 64 bytes assumed
  by the upstream C++ reader;
- the first block can be read and edited safely.

For safety:

- the unknown section is preserved byte-for-byte;
- numeric edits are recommended (they do not change the block size);
- strings must keep their length in tactical saves; the editor enforces it;
- always test an edited tactical save on a copy first.

## Build

```bash
python -m pip install pyinstaller
python build_exe.py
```

This produces `dist/XCOM_Save_Editor/` and
`dist/XCOM_Save_Editor_portable.zip`. The executable is unsigned, so Windows
SmartScreen or an antivirus may ask for confirmation the first time.

The native LZO helper is built from minilzo:

```bat
cd gui\native
build_native.bat
```

## Tests

```bash
python tests/test_core.py -v
```

Synthetic tests run everywhere. Real-save tests run when the save folder exists
(or `XCOM_SAVE_DIR` is set).

## Limitations

- No XCOM 2 / War of the Chosen support (different format).
- The tactical trailing section is preserved, not edited.
- Item names are read from the local game; if not found, identifiers are shown.
- The UI is available in Spanish and English; this document is the English
  overview.

## Credits and licence

- [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave) and contributors for
  the original format research and C++ tools.
- minilzo (Markus Oberhumer) for LZO compression.
- Python core and GUI by this fork.

GPL-2.0. See [LICENSE](LICENSE) and [docs/AVISO-LEGAL.md](docs/AVISO-LEGAL.md).
