# XCOM Save Editor

[English](README.md) | [Español](README.es.md) | [Русский](README.ru.md) | [Deutsch](README.de.md) | **Polski** | [Français](README.fr.md)

Graficzny edytor zapisów dla **XCOM: Enemy Unknown** oraz **XCOM: Enemy Within**
(PC). Jest to fork projektu [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave):
oryginalna biblioteka C++ pozostaje jako odniesienie, a rdzeń edytora i GUI są
napisane w Pythonie/Tkinter.

> Projekt nieoficjalny. XCOM i jego zasoby należą do ich właścicieli.
> To repozytorium nie zawiera plików gry, zapisów, portretów, tekstów lokalizacji
> ani innego materiału z gry.

**Repozytorium:** <https://github.com/erickfar/xcom-save-editor>  
**Pobieranie wersji portable:** <https://github.com/erickfar/xcom-save-editor/releases/latest>

## Stan

- **Enemy Unknown (EU)**: przetestowano na **127 lokalnych zapisach** (23 geoscape,
  104 taktyczne). Serializator odtwarza nieskompresowany ładunek bajt po bajcie
  dla wszystkich 127.
- **Enemy Within (EW)**: format jest obsługiwany; przetestowano na jednym zapisie
  taktycznym EW.
- **Zapisy taktyczne (w trakcie misji)**: obsługiwane w trybie bezpiecznym.
  Pierwszy blok można edytować; nieudokumentowana sekcja końcowa jest zachowywana
  dosłownie.

## Funkcje

- **Automatyczne wykrywanie folderu zapisów**, w tym przekierowanych folderów
  Dokumenty (OneDrive, inny dysk itd.).
- Przeglądarka zapisów ze slotem, typem (geoscape/taktyczny), **datą modyfikacji
  pliku**, opisem oraz flagami ironman i autozapis. Kolumny sortują się jednym
  kliknięciem, a domyślnie na początku są najnowsze.
- **Edycja wyposażenia żołnierzy** dla żołnierzy geoscape: pancerz, pistolet, duże
  bronie i małe przedmioty, z nazwami odczytywanymi z lokalnej instalacji gry.
- **Podsumowanie** z gotówką, naukowcami, inżynierami, żołnierzami, satelitami
  i paniką.
- **Żołnierze**: nazwa, przezwisko, stopień, klasa, status, bazowe PŻ, celność,
  wola, XP, zabójstwa i misje. Lista jest sortowana od najsilniejszych; ranni,
  MIA i KIA są domyślnie ukryci.
- **Umiejętności**: drzewo klasy według stopni, jedna umiejętność na stopień;
  wyższe stopnie są zablokowane, a rekrutowi można przypisać klasę. Dodatkowe
  umiejętności są zachowywane.
- **Baza**: tylko bieżące badania, projekty kuźni i budowa; bieżące badanie ma
  stan „Badane”, można edytować tylko jego godziny.
- **Hangar**: przechwytywacze i Firestorm z znakiem wywoławczym, typem, stanem,
  PŻ, bronią i podsumowaniem Skyranger; można edytować znak, PŻ i broń.
- **Jednostki taktyczne**: żołnierze i obcy, bazowe/efektywne PŻ, celność, wola,
  stopień i XP.
- **Przedmioty**: ekwipunek z nazwami odczytywanymi z lokalnej gry i edytowalną
  ilością.
- **Kraje**: finansowanie, panika i stan satelity.
- **Zaawansowane**: wewnętrzne drzewo zapisu z wyszukiwaniem, dla właściwości
  bez osobnego widoku. Zawiera pomoc kontekstową.
- **Bezpieczny zapis**: automatyczna kopia zapasowa, zapis atomowy, odbudowa CRC
  i weryfikacja przez ponowne odczytanie pliku przed jego zastąpieniem.
- Ciemny **interfejs** w sześciu językach (polski, angielski, hiszpański, rosyjski,
  niemiecki, francuski) z aktywnym selektorem języka i zapamiętywaną preferencją.
  Bez zewnętrznych zależności Pythona (tylko Tkinter).

## Szybki start

1. Rozpakuj `XCOM_Save_Editor_portable.zip` do folderu z prawem zapisu.
2. Uruchom `XCOM_Save_Editor.exe`.
3. Aplikacja sprawdza typowe lokalizacje:
   - `Documents\My Games\XCOM - Enemy Unknown\XComGame\SaveData`
   - `Documents\My Games\XCOM - Enemy Within\XComGame\SaveData`
   - Jeśli Dokumenty są przekierowane do OneDrive lub na inny dysk, używana jest
     rzeczywista ścieżka.
4. Wybierz zapis, zmień co trzeba i naciśnij **Zapisz zmiany**.
5. Przed nadpisaniem tworzona jest kopia zapasowa w `backups\<timestamp>\`.
6. Selektor w nagłówku zmienia język interfejsu; preferencja jest zapamiętywana
   na następne uruchomienie.

Folder możesz też wybrać ręcznie za pomocą **Wybierz folder…**.

### Uruchamianie ze źródeł

```bash
python gui/run_editor.py
```

Wymagania: Python 3.9+ z Tkinter (dołączony do oficjalnego instalatora Windows).
Do uruchomienia GUI nie są potrzebne żadne pakiety.

Opcjonalnie:

```bash
python gui/run_editor.py --tab Soldiers "C:\path\to\SaveData\save10"
```

## Zapisy taktyczne

Format taktyczny nigdy nie został w pełni udokumentowany przez oryginalny projekt.
Ten edytor ustalił, że:

- po pierwszym bloku punktu kontrolnego następuje duża nieudokumentowana sekcja
  stanu (często setki KB lub kilka MB);
- szablony aktorów przechowują **3 bajty** parametrów wczytywania, a nie 64 bajty
  zakładane przez oryginalny czytnik C++;
- pierwszy blok można bezpiecznie odczytać i edytować.

Dla bezpieczeństwa:

- nieznana sekcja jest zachowywana **bajt po bajcie**;
- zmiany numeryczne (PŻ, celność, XP, ilości itd.) nie zmieniają rozmiaru bloku
  i to one są zalecane;
- ciągi znaków w zapisie taktycznym muszą zachować swoją długość; edytor ostrzega
  i blokuje zmianę długości;
- zawsze najpierw testuj edytowany zapis taktyczny na kopii.

## Kompilacja

### Plik wykonywalny

```bash
python build_exe.py
```

Tworzy `dist/XCOM_Save_Editor/` i `dist/XCOM_Save_Editor_portable.zip`. Wymaga
PyInstaller:

```bash
python -m pip install pyinstaller
```

Plik wykonywalny nie jest podpisany. Windows SmartScreen lub antywirus mogą przy
pierwszym uruchomieniu poprosić o potwierdzenie. Jeśli chcesz tego uniknąć,
uruchom program ze źródeł lub zbuduj własną kopię.

### Natywna biblioteka pomocnicza LZO

Kompresją LZO zajmuje się `gui/native/xcom_lzo.dll`, zbudowany z minilzo (tej
samej biblioteki, której używa xcomsave). Aby przebudować go w Windows z Visual
Studio:

```bat
cd gui\native
build_native.bat
```

Dołączone są źródła (`xcom_lzo.c`) oraz licencja oryginalnego projektu.

## Struktura

```
XCOM Save Editor/
├── gui/
│   ├── run_editor.py          program uruchamiający
│   ├── assets/                ikona aplikacji
│   ├── native/                pomocnik LZO i jego źródła
│   └── xcom_editor/
│       ├── app.py             okno główne
│       ├── dialogs.py         okna dialogowe edycji
│       ├── equipment.py       katalog wyposażenia żołnierzy
│       ├── parser.py          czytnik zapisów
│       ├── model.py           model danych
│       ├── serializer.py      zapis całego modelu
│       ├── saver.py           patchowanie, kompresja, CRC i zapis
│       ├── sections.py        widoki wysokiego poziomu
│       ├── paths.py           wykrywanie folderów
│       ├── game_data.py       nazwy odczytywane z gry (opcjonalnie)
│       └── theme.py           motyw wizualny
├── tests/                     testy rdzenia
├── docs/                      dokumentacja techniczna i prawna
├── xcom2json.cpp, xcomreader.cpp, xcomwriter.cpp, …
│                              oryginalny kod C++ z forka (odniesienie)
└── build_exe.py               pakowanie PyInstaller
```

## Testy

```bash
python tests/test_core.py -v
```

Testy syntetyczne działają na dowolnym komputerze. Testy na prawdziwych zapisach
uruchamiają się, gdy istnieje folder zapisów (lub gdy ustawiono `XCOM_SAVE_DIR`).

## Ograniczenia

- Brak obsługi **XCOM 2** i **War of the Chosen** (inny format).
- Nieznana sekcja taktyczna jest zachowywana, a nie edytowana.
- Nazwy przedmiotów nie są dołączone: są odczytywane z lokalnej instalacji gry,
  gdy jest dostępna. Bez gry wyświetlane są identyfikatory.
- Katalog wyposażenia skalibrowano na zapisach Enemy Unknown. W Enemy Within
  niektóre identyfikatory przedmiotów mogą się różnić.
- Nazwy jednostek obcych pochodzą z identyfikatora klasy zapisanego w zapisie,
  a nie z tekstów gry.

## Wesprzyj projekt

Edytor jest bezpłatny i taki pozostanie. Jeśli jest przydatny, możesz wesprzeć rozwój dobrowolną darowizną przez PayPal:

<https://www.paypal.com/donate/?hosted_button_id=A3CCNXTVYHUR2>

Darowizny są dobrowolne i nie odblokowują funkcji. Pomagają finansować utrzymanie, ulepszenia edytora i inne narzędzia.

## Podziękowania i licencja

- [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave) i współtwórcy:
  format, oryginalny czytnik i zapis C++ oraz narzędzia JSON.
- minilzo (Markus Oberhumer) do kompresji LZO.
- Rdzeń w Pythonie i GUI: ten fork.

Rozpowszechniany na licencji **GPL-2.0** (zob. [LICENSE](LICENSE)). Nie zawiera
materiału z gry. Zobacz [docs/AVISO-LEGAL.md](docs/AVISO-LEGAL.md).

---

[English](README.md) · [Español](README.es.md) · [Русский](README.ru.md) · [Deutsch](README.de.md) · [Français](README.fr.md)
