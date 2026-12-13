# XCOM Save Editor

[English](README.md) | [Español](README.es.md) | [Русский](README.ru.md) | **Deutsch** | [Polski](README.pl.md) | [Français](README.fr.md)

Ein grafischer Spielstand-Editor für **XCOM: Enemy Unknown** und **XCOM: Enemy Within**
(PC). Es ist ein Fork von [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave):
Die ursprüngliche C++-Bibliothek bleibt als Referenz erhalten; der Editor-Kern und die
GUI sind in Python/Tkinter geschrieben.

> Inoffizielles Projekt. XCOM und seine Inhalte gehören ihren jeweiligen Rechteinhabern.
> Dieses Repository enthält keine Spieldateien, Spielstände, Porträts, Lokalisierungstexte
> oder sonstiges Spielmaterial.

**Repository:** <https://github.com/erickfar/xcom-save-editor>  
**Portable Download:** <https://github.com/erickfar/xcom-save-editor/releases/latest>

## Status

- **Enemy Unknown (EU)**: getestet mit **127 lokalen Spielständen** (23 Geoscape, 104
  taktisch). Der Serialisierer reproduziert die unkomprimierte Nutzlast für alle 127
  bytegenau.
- **Enemy Within (EW)**: Format unterstützt; mit einem taktischen EW-Spielstand getestet.
- **Taktische (Missions-)Spielstände**: im sicheren Modus unterstützt. Der erste Block ist
  bearbeitbar; der undokumentierte Bereich am Ende wird unverändert bewahrt.

## Funktionen

- **Automatische Erkennung des Spielstandordners**, auch bei umgeleiteten
  Dokumente-Ordnern (OneDrive, anderes Laufwerk usw.).
- Spielstand-Browser mit Slot, Typ (Geoscape/taktisch), **Änderungsdatum der Datei**,
  Beschreibung sowie Ironman- und Autosave-Kennzeichen. Die Spalten lassen sich per Klick
  sortieren und zeigen standardmäßig die neuesten Einträge zuerst.
- **Bearbeitung der Soldatenausrüstung** für Geoscape-Soldaten: Rüstung, Pistole, große
  Waffen und kleine Gegenstände, mit Namen aus der lokalen Spielinstallation.
- **Übersicht** mit Geld, Wissenschaftlern, Ingenieuren, Soldaten, Satelliten und Panik.
- **Soldaten**: Name, Spitzname, Rang, Klasse, Status, Basis-HP, Zielgenauigkeit,
  Willenskraft, XP, Abschüsse und Missionen. Die Liste ist nach Stärke sortiert;
  Verwundete, MIA und KIA sind standardmäßig ausgeblendet.
- **Fähigkeiten**: Klassenbaum pro Rang, eine Fähigkeit pro Rang; höhere Ränge sind
  gesperrt, einem Rekruten kann eine Klasse zugewiesen werden. Zusätzliche
  Fähigkeiten bleiben erhalten.
- **Basis**: nur laufende Forschung, Gießerei- und Bauprojekte; die aktuelle
  Forschung heißt „Wird erforscht“, nur ihre Stunden sind editierbar.
- **Hangar**: Abfangjäger und Firestorms mit Rufzeichen, Typ, Status, HP, Waffe und
  Skyranger-Übersicht; Rufzeichen, HP und Waffe sind editierbar.
- **Taktische Einheiten**: Soldaten und Aliens, Basis-/effektive HP, Zielgenauigkeit,
  Willenskraft, Rang und XP.
- **Gegenstände**: Inventar mit Namen aus der lokalen Spielinstallation und editierbaren
  Mengen.
- **Länder**: Finanzierung, Panik und Satellitenstatus.
- **Erweitert**: interner Spielstandsbaum mit Suche, für Eigenschaften ohne eigene
  Ansicht. Enthält kontextbezogene Hilfe.
- **Sicheres Speichern**: automatische Sicherung, atomares Schreiben, CRC-Neuaufbau und
  Prüfung durch erneutes Einlesen, bevor die Datei ersetzt wird.
- Dunkle Oberfläche auf **Spanisch, Englisch, Russisch, Deutsch, Polnisch und
  Französisch** mit Live-Sprachauswahl und gespeicherter Einstellung. Keine
  Python-Laufzeitabhängigkeiten von Drittanbietern (nur Tkinter).

## Schnellstart

1. Entpacke `XCOM_Save_Editor_portable.zip` in einen beschreibbaren Ordner.
2. Starte `XCOM_Save_Editor.exe`.
3. Die App sucht an den üblichen Orten:
   - `Documents\My Games\XCOM - Enemy Unknown\XComGame\SaveData`
   - `Documents\My Games\XCOM - Enemy Within\XComGame\SaveData`
   - Wenn Documents auf OneDrive oder ein anderes Laufwerk umgeleitet ist, wird der
     tatsächliche Pfad verwendet.
4. Wähle einen Spielstand, bearbeite, was du brauchst, und drücke **Änderungen speichern**.
5. Vor dem Überschreiben wird unter `backups\<timestamp>\` eine Sicherung angelegt.
6. Der Selektor in der Kopfzeile wechselt zwischen **Español**, **English**,
   **Русский**, **Deutsch**, **Polski** und **Français**; die Einstellung wird für
   den nächsten Start gespeichert.

Du kannst den Ordner auch manuell mit **Ordner wählen…** auswählen.

### Aus dem Quellcode starten

```bash
python gui/run_editor.py
```

Voraussetzungen: Python 3.9+ mit Tkinter (im offiziellen Windows-Installer enthalten).
Zum Starten der GUI sind keine Pakete nötig.

Optional:

```bash
python gui/run_editor.py --tab Soldiers "C:\path\to\SaveData\save10"
```

## Taktische Spielstände

Das taktische Format wurde vom ursprünglichen Projekt nie vollständig dokumentiert. Dieser
Editor hat herausgefunden:

- auf den ersten Checkpoint-Block folgt ein großer undokumentierter Zustandsbereich (oft
  Hunderte KB oder mehrere MB);
- Actor-Templates speichern **3 Byte** an Ladeparametern, nicht die 64 Byte, die der
  ursprüngliche C++-Leser annahm;
- der erste Block lässt sich sicher lesen und bearbeiten.

Zur Sicherheit:

- der unbekannte Bereich wird **bytegenau** bewahrt;
- numerische Änderungen (HP, Zielgenauigkeit, XP, Mengen usw.) ändern nichts an der
  Blockgröße und sind die empfohlenen;
- Strings in einem taktischen Spielstand müssen ihre Länge behalten; der Editor warnt und
  blockiert eine Längenänderung;
- teste einen bearbeiteten taktischen Spielstand immer zuerst an einer Kopie.

## Build

### Ausführbare Datei

```bash
python build_exe.py
```

Erzeugt `dist/XCOM_Save_Editor/` und `dist/XCOM_Save_Editor_portable.zip`. Erfordert
PyInstaller:

```bash
python -m pip install pyinstaller
```

Die ausführbare Datei ist nicht signiert. Windows SmartScreen oder ein Antivirus kann beim
ersten Start eine Bestätigung verlangen. Wenn du das vermeiden willst, starte aus dem
Quellcode oder baue deine eigene Kopie.

### Nativer LZO-Helfer

Die LZO-Kompression übernimmt `gui/native/xcom_lzo.dll`, gebaut aus minilzo (derselben
Bibliothek, die xcomsave verwendet). Zum Neubauen unter Windows mit Visual Studio:

```bat
cd gui\native
build_native.bat
```

Der Quellcode (`xcom_lzo.c`) und die Lizenz des ursprünglichen Projekts sind enthalten.

## Struktur

```
XCOM Save Editor/
├── gui/
│   ├── run_editor.py          Starter
│   ├── assets/                Anwendungssymbol
│   ├── native/                LZO-Helfer und sein Quellcode
│   └── xcom_editor/
│       ├── app.py             Hauptfenster
│       ├── dialogs.py         Bearbeitungsdialoge
│       ├── equipment.py       Katalog der Soldatenausrüstung
│       ├── parser.py          Spielstand-Leser
│       ├── model.py           Datenmodell
│       ├── serializer.py      vollständiger Modellschreiber
│       ├── saver.py           Patching, Kompression, CRC und Speichern
│       ├── sections.py        übergeordnete Ansichten
│       ├── paths.py           Ordnererkennung
│       ├── game_data.py       aus dem Spiel gelesene Namen (optional)
│       └── theme.py           visuelles Thema
├── tests/                     Kern-Tests
├── docs/                      technische und rechtliche Dokumentation
├── xcom2json.cpp, xcomreader.cpp, xcomwriter.cpp, …
│                              ursprünglicher C++-Code des Forks (Referenz)
└── build_exe.py               PyInstaller-Paketierung
```

## Tests

```bash
python tests/test_core.py -v
```

Synthetische Tests laufen auf jedem Rechner. Tests mit echten Spielständen laufen, wenn der
Spielstandordner existiert (oder `XCOM_SAVE_DIR` gesetzt ist).

## Einschränkungen

- Keine Unterstützung für **XCOM 2** oder **War of the Chosen** (anderes Format).
- Der unbekannte taktische Bereich wird bewahrt, nicht bearbeitet.
- Gegenstandsnamen sind nicht enthalten: Sie werden aus der lokalen Spielinstallation
  gelesen, sofern vorhanden. Ohne das Spiel werden Bezeichner angezeigt.
- Der Ausrüstungskatalog wurde mit Spielständen von Enemy Unknown kalibriert. In Enemy
  Within können einige Gegenstands-IDs abweichen.
- Alien-Einheitsnamen stammen aus dem im Spielstand gespeicherten Klassenbezeichner, nicht
  aus Spieltexten.

## Projekt unterstützen

Der Editor ist kostenlos und bleibt kostenlos. Wenn er dir hilft, kannst du die Entwicklung mit einer freiwilligen PayPal-Spende unterstützen:

<https://www.paypal.com/donate/?hosted_button_id=A3CCNXTVYHUR2>

Spenden sind freiwillig und schalten keine Funktionen frei. Sie helfen bei Wartung, Verbesserungen und weiteren Werkzeugen.

## Danksagung und Lizenz

- [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave) und Mitwirkende:
  Format, ursprünglicher C++-Leser/-Schreiber und JSON-Werkzeuge.
- minilzo (Markus Oberhumer) für die LZO-Kompression.
- Python-Kern und GUI stammen von diesem Fork.

Verteilt unter **GPL-2.0** (siehe [LICENSE](LICENSE)). Es ist kein Spielmaterial
enthalten. Siehe [docs/AVISO-LEGAL.md](docs/AVISO-LEGAL.md).

---

[English](README.md) · [Español](README.es.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Français](README.fr.md)
