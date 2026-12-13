# Desarrollo

## Requisitos

- Windows 10/11 (probado en Windows con Python 3.9 x64).
- Python 3.9+ con Tkinter.
- Para empaquetar: PyInstaller 5.13+ (probado con 5.13.2).
- Para recompilar el ayudante LZO: Visual Studio 2015 o superior (MSVC).

La app no necesita paquetes de Python para ejecutarse.

## Ejecutar desde el código

```bash
python gui/run_editor.py
```

Con una partida concreta y una pestaña inicial (útil para pruebas):

```bash
python gui/run_editor.py --tab Soldados "C:\...\SaveData\save10"
```

## Pruebas

```bash
python tests/test_core.py -v
```

- `SyntheticTests` construye una partida mínima y prueba parseo, edición,
  serialización, guardado y backup.
- `RealSavesTests` usa la carpeta real de Documentos o `XCOM_SAVE_DIR`.

Para ejecutar solo las sintéticas en un equipo sin XCOM, las reales se omiten
automáticamente.

## Compilar el ejecutable

```bash
python -m pip install pyinstaller
python build_exe.py
```

- `--onedir` (por defecto): `dist/XCOM_Save_Editor/`.
- `--onefile`: añade el argumento al script.

El script copia README, licencia y documentación al lado del ejecutable y genera
un ZIP portable.

Si PyInstaller no está en el Python global, crea un entorno dentro de
`tools/venv`:

```bash
python -m venv tools/venv
tools/venv/Scripts/python -m pip install pyinstaller
tools/venv/Scripts/python build_exe.py
```

`tools/` no se publica.

## Ayudante LZO

`gui/native/xcom_lzo.c` envuelve minilzo con tres funciones exportadas:

```c
int xcom_lzo_init(void);
int xcom_lzo_decompress(const unsigned char*, lzo_uint, unsigned char*, lzo_uint*);
int xcom_lzo_compress(const unsigned char*, lzo_uint, unsigned char*, lzo_uint*);
```

Compilación (x64, CRT estático):

```bat
call "C:\Program Files (x86)\Microsoft Visual Studio 14.0\VC\vcvars64.bat"
cl /nologo /LD /MT /O2 /D_CRT_SECURE_NO_WARNINGS ^
   /I"..\..\minilzo-2.09" ^
   xcom_lzo.c "..\..\minilzo-2.09\minilzo.c" /Fe:xcom_lzo.dll
```

El resultado se copia a `gui/native/xcom_lzo.dll`. `lzo.py` lo busca en:

1. `XCOM_LZO_DLL` (variable de entorno),
2. `native/` junto al ejecutable o al paquete,
3. `_MEIPASS/native` en PyInstaller,
4. `gui/native/` en el repositorio.

## Idiomas

La interfaz usa `gui/xcom_editor/i18n.py`. Las cadenas en español son las claves
y el diccionario `EN` contiene la versión inglesa. Los idiomas adicionales viven
en `gui/xcom_editor/locales/`:

- `ru.py` — ruso
- `de.py` — alemán
- `pl.py` — polaco
- `fr.py` — francés

Cada tabla se indexa por la cadena **inglesa** (`EN`), lo que permite reutilizar
la misma traducción para varias claves en español y mantener el inglés como
fallback. El selector de la cabecera cambia el idioma en caliente, reconstruye la
ventana y guarda la preferencia en
`%LOCALAPPDATA%\XCOM Save Editor\settings.json`.

Para forzar un idioma en pruebas:

```bash
set XCOM_EDITOR_LANG=ru
python gui/run_editor.py
```

Códigos disponibles: `es`, `en`, `ru`, `de`, `pl`, `fr`.

Los nombres de rangos, clases, países y objetos se leen de la instalación del
juego en el idioma de la interfaz (`INT` para inglés); si no existe, se usan
resúmenes genéricos. No se incluyen textos del juego en el repositorio.

## Habilidades de soldado

`gui/xcom_editor/perks.py` contiene los árboles de clase y la tabla de IDs
internos de `EPerk`. El save guarda un array fijo `m_kChar.aUpgrades`; cada
índice es un perk y el valor `1` indica que el soldado lo tiene. El diálogo
muestra una elección por rango (radio buttons), deshabilita los rangos superiores
al rango actual, conserva las habilidades que no pertenecen al árbol (genes, MEC,
oficial) y escribe el array al aplicar.

Para un recluta sin clase, el diálogo ofrece asignar una clase. El cambio
reescribe `TSoldier.kClass.eType`, `eWeaponType` y `strName` y usa el serializador
completo; es una operación de tamaño variable y solo se aplica a partidas de
estrategia.

Los árboles se contrastaron con las páginas de clase de Ufopaedia para EU2012:
Asalto, Francotirador, Pesado y Apoyo. Los IDs de la parte alta del enum
(Gunslinger = 95, HEAT Ammo = 91, Smoke and Mirrors = 92, Rocketeer = 93,
Mayhem = 94) se verificaron con soldados reales de la partida de prueba.

## Base: investigación, forja y construcción

`gui/xcom_editor/base_data.py` lee:

- `XGFacility_Labs.m_arrResearched`, `m_kProject` (tecnología actual);
- `XGFacility_Engineering.m_arrFoundryHistory` y `m_arrFoundryProjects`;
- `m_arrFacilityProjects`, `m_arrItemProjects` y `XGBase.m_arrFacilities`.

Las vistas muestran únicamente proyectos en curso y permiten editar las horas
restantes. Las tecnologías ya investigadas, las pendientes y el historial de la
forja no se listan: cambiarlos directamente no reconstruye dependencias,
desbloqueos ni recursos. Los arrays son de tamaño fijo, así que se parchean en el
lugar; no se añaden ni eliminan proyectos. El juego aplica recompensas y
desbloqueos cuando termina el proyecto activo.

Al editar arrays numéricos usa `saver.set_array_int`; el parser calcula el
desplazamiento de cada `ArrayElement` desde el inicio real del array.

## Hangar

`gui/xcom_editor/hangar_data.py` lee los checkpoints `XGShip_Interceptor` y
`XGShip_Dropship`. De cada nave toma `m_strCallsign`, `m_iHP`, `m_iStatus`,
`m_eWeapon` y los campos base de `m_kTShip` (tipo, velocidad, blindaje, rango).
Las armas de nave se guardan como `eItem_IntWeap_*`; la interfaz las traduce a
los nombres `eShipWeapon_*` de la localización y escribe de vuelta el enum de
item. Cambiar el arma usa el serializador porque el nombre del enum puede cambiar
de longitud.

El Skyranger aporta capacidad, misiones y número de mejoras. Las mejoras
globales de armas/naves y los proyectos de la forja no se editan aquí: pertenecen
a la configuración del juego o a la pestaña Base.

## Añadir un campo a una vista

1. Localiza la clase del checkpoint en `sections.py` (`XGStrategySoldier`,
   `XGHeadQuarters`, `XGCountry`, etc.).
2. Obtén la propiedad con `_prop`, `_struct_prop` o `_static`.
3. Añade el valor al dataclass de la fila y a la tabla de `app.py`.
4. Para editar, guarda la propiedad en la fila y llama a `saver.set_int`,
   `set_string`, etc.
5. Añade una prueba sintética o real.

## Convenciones

- Los offsets son **absolutos dentro del payload descomprimido**, no del archivo.
- No se usan dependencias externas en el núcleo.
- Los textos de UI están en español; los identificadores y comentarios técnicos
  pueden estar en inglés.
- Cualquier cambio en el parser debe ir acompañado de una comprobación de
  serialización exacta (`encode_raw(save) == save.uncompressed`).

## Depuración

- `Registro` en la app muestra la carga, guardado y errores.
- `run_editor.py` escribe un log de arranque en
  `%TEMP%\xcom_save_editor_crash.log` si algo falla antes de abrir la ventana.
- Para inspeccionar una propiedad concreta:

```python
from xcom_editor.parser import parse_save
from xcom_editor.sections import strategy_soldiers
from xcom_editor.game_data import Localization

save = parse_save(r"...\save10")
loc = Localization(save.header.language)
for s in strategy_soldiers(save, loc):
    print(s.full_name, s.rank_name, s.hp, s.aim, s.will)
```
