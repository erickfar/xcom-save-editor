# XCOM Save Editor

[English](README.md) | **Español** | [Русский](README.ru.md) | [Deutsch](README.de.md) | [Polski](README.pl.md) | [Français](README.fr.md)

Editor gráfico de partidas para **XCOM: Enemy Unknown** y **XCOM: Enemy Within**
(versiones de PC). Es un fork del proyecto [xcomsave](https://github.com/tracktwo/xcomsave)
de tracktwo, con un núcleo reescrito en Python y una interfaz Tkinter pensada
para usarse sin editar JSON a mano.

> Proyecto no oficial. XCOM y sus contenidos son propiedad de sus respectivos
> titulares. Este repositorio no incluye archivos del juego, partidas, retratos,
> textos de localización ni ningún otro material del juego.

**Repositorio:** <https://github.com/erickfar/xcom-save-editor>  
**Descarga portable:** <https://github.com/erickfar/xcom-save-editor/releases/latest>

## Estado

- **Enemy Unknown (EU)**: probado con **127 partidas locales** (23 de geoscape y
  104 tácticas). El serializador reproduce el contenido descomprimido byte a
  byte en las 127.
- **Enemy Within (EW)**: el formato está soportado y se probó con una partida
  táctica de EW. No hay una partida EW de geoscape en la batería local; el
  formato comparte la estructura del código original.
- **Partidas tácticas (en misión)**: soportadas en modo seguro. Se edita el
  primer bloque de la partida y se conserva intacta la sección desconocida que
  el juego guarda después.

## Funciones

- **Detección automática** de la carpeta de partidas, incluida la redirección de
  Documentos a otra unidad (OneDrive, `D:\...`, etc.).
- Lista de partidas con ranura, tipo (geoscape/táctica), fecha de modificación,
  descripción, ironman y autoguardado. Las columnas se ordenan con un clic y por
  defecto se muestran de la más reciente a la más antigua.
- Edición de equipo de los soldados de geoscape: armadura, pistola, armas
  grandes y objetos pequeños, con nombres leídos de la instalación del juego.
- **Resumen** con dinero, científicos, ingenieros, soldados, satélites y pánico.
- **Soldados**: nombre, apodo, rango, clase, estado, PV, puntería, voluntad, XP,
  bajas y misiones. La lista se ordena por fuerza y oculta por defecto a heridos
  y KIA, con opción de incluirlos. Incluye el **árbol de habilidades por clase y
  rango**, con una elección por rango, bloqueo de rangos superiores y asignación
  de clase a un recluta.
- **Base**: solo se muestran investigaciones, proyectos de forja y
  construcciones en curso; la investigación actual aparece como **Investigando**
  y solo se editan sus horas, manteniendo dependencias y recursos.
- **Hangar**: interceptores y Firestorms con indicativo, tipo, estado, PV
  actuales, arma asignada y bajas, además de un resumen del Skyranger. Se pueden
  editar indicativo, PV actuales y arma.
- **Unidades tácticas**: soldados y alienígenas, PV base, PV actuales, puntería,
  voluntad, rango y XP.
- **Objetos**: inventario con nombres leídos de la instalación del juego y
  cantidades editables.
- **Países**: financiación, pánico y satélite.
- **Avanzado**: árbol interno de la partida con buscador, para propiedades que
  no tienen una vista propia. Incluye ayuda contextual.
- **Guardado seguro**: copia de seguridad automática, escritura atómica,
  recálculo de CRC y verificación releyendo el archivo antes de sustituirlo.
- Interfaz oscura en **español, inglés, ruso, alemán, polaco y francés**, con
  selector de idioma y preferencia guardada. Sin dependencias externas de Python
  (Tkinter).

## Uso rápido

1. Descomprime `XCOM_Save_Editor_portable.zip` en una carpeta escribible.
2. Ejecuta `XCOM_Save_Editor.exe`.
3. La app detecta las carpetas habituales:
   - `Documentos\My Games\XCOM - Enemy Unknown\XComGame\SaveData`
   - `Documentos\My Games\XCOM - Enemy Within\XComGame\SaveData`
   - Si usas OneDrive o moviste Documentos, la app sigue la ruta real.
4. Selecciona una partida, edita lo que necesites y pulsa **Guardar cambios**.
5. Antes de sobrescribir se crea una copia en `backups\<fecha>\`.
6. El selector de la cabecera cambia entre **Español**, **English**, **Русский**,
   **Deutsch**, **Polski** y **Français**; la preferencia se guarda para la
   próxima ejecución.

También puedes elegir la carpeta a mano con **Elegir carpeta…**.

### Ejecutar desde el código

```bash
python gui/run_editor.py
```

Requisitos: Python 3.9 o superior con Tkinter (incluido en el instalador
oficial de Windows). No hace falta instalar paquetes para ejecutar la app.

Opcionalmente:

```bash
python gui/run_editor.py --tab Soldados "C:\ruta\a\SaveData\save10"
```

## Partidas tácticas

El formato táctico no está completamente documentado por el proyecto original.
Este editor encontró que:

- tras el primer bloque hay una sección de estado que no se comprende por
  completo (a menudo cientos de KB o varios MB);
- las plantillas de actores guardan **3 bytes** de parámetros, no los 64 que
  asumía el lector C++ original;
- el primer bloque sí se puede leer y editar.

Por seguridad:

- La sección desconocida se conserva **byte a byte**.
- Los cambios numéricos (PV, puntería, XP, cantidades, etc.) no cambian el
  tamaño del bloque y son los recomendados.
- Los textos de una partida táctica deben conservar la misma longitud. El
  editor lo avisa y lo impide si intentas cambiarla.
- Haz siempre una copia antes de probar una partida editada en el juego.

## Instalación y compilación

### Ejecutable

```bash
python build_exe.py
```

Genera `dist/XCOM_Save_Editor/` y `dist/XCOM_Save_Editor_portable.zip`. Requiere
PyInstaller:

```bash
python -m pip install pyinstaller
```

El ejecutable no está firmado. Windows SmartScreen o un antivirus pueden pedir
confirmación la primera vez. Si prefieres evitarlo, ejecuta desde el código o
compila tu propia copia.

### Ayudante LZO nativo

La compresión LZO se hace con `gui/native/xcom_lzo.dll`, construido a partir de
minilzo (la misma librería que usa xcomsave). Para recompilarlo en Windows con
Visual Studio:

```bat
cd gui\native
build_native.bat
```

También se incluye el código fuente (`xcom_lzo.c`) y la licencia del proyecto
original.

## Estructura

```
XCOM Save Editor/
├── gui/
│   ├── run_editor.py          lanzador
│   ├── assets/                icono de la aplicación
│   ├── native/                ayudante LZO y su código fuente
│   └── xcom_editor/
│       ├── app.py             ventana principal
│       ├── base_data.py       investigación, forja y construcción
│       ├── dialogs.py         diálogos de edición
│       ├── hangar_data.py     naves y Skyranger
│       ├── perks.py           árboles de habilidades
│       ├── parser.py          lector de partidas
│       ├── model.py           modelo de datos
│       ├── serializer.py      escritura completa del modelo
│       ├── saver.py           parcheo, compresión, CRC y guardado
│       ├── sections.py        vistas de alto nivel
│       ├── paths.py           detección de carpetas
│       ├── game_data.py       nombres leídos del juego (opcional)
│       └── theme.py           tema visual
├── tests/                     pruebas del núcleo
├── docs/                      documentación técnica y legal
├── xcom2json.cpp, xcomreader.cpp, xcomwriter.cpp, …
│                              código C++ original del fork (referencia)
└── build_exe.py               empaquetado con PyInstaller
```

## Pruebas

```bash
python tests/test_core.py -v
```

Las pruebas sintéticas funcionan en cualquier equipo. Las de partidas reales se
activan si existe la carpeta de guardado (o con `XCOM_SAVE_DIR`).

## Limitaciones

- No soporta **XCOM 2** ni **War of the Chosen** (otro formato).
- La sección táctica desconocida no se edita; solo se conserva.
- No se incluyen nombres de objetos del juego: se leen de la instalación local
  cuando está disponible. Si no se encuentra el juego, se muestran identificadores.
- El selector de idioma cambia la interfaz al instante (español, inglés, ruso,
  alemán, polaco y francés).
- El catálogo de equipo se calibró con partidas de Enemy Unknown. En Enemy
  Within algunos identificadores de objeto pueden variar.
- Los nombres de unidades alienígenas se muestran a partir del identificador de
  clase guardado en la partida, no de textos del juego.

## Apoyar el proyecto

Este editor es software libre y seguirá siéndolo. Si te resulta útil, puedes
apoyar su desarrollo con una donación voluntaria por PayPal:

<https://www.paypal.com/donate/?hosted_button_id=A3CCNXTVYHUR2>

Las donaciones son opcionales y no desbloquean funciones. Ayudan a financiar el
mantenimiento, nuevas mejoras del editor y otras herramientas.

## Créditos y licencia

- [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave) y sus colaboradores:
  formato, lector/escritor C++ original y utilidades JSON.
- minilzo (Markus Oberhumer) para la compresión LZO.
- El núcleo Python y la interfaz son trabajo de este fork.

Distribuido bajo **GPL-2.0** (ver [LICENSE](LICENSE)). No se incluye material
del juego. Consulta [docs/AVISO-LEGAL.md](docs/AVISO-LEGAL.md).

---

[English](README.md) · [Русский](README.ru.md) · [Deutsch](README.de.md) · [Polski](README.pl.md) · [Français](README.fr.md)
