# XCOM Save Editor — guía de la carpeta

Repositorio: <https://github.com/erickfar/xcom-save-editor>  
Descargas: <https://github.com/erickfar/xcom-save-editor/releases>

Todo lo necesario para usar, compilar y publicar el editor está aquí.

La aplicación es gratuita. Si te resulta útil, puedes apoyar su desarrollo con una
donación voluntaria: <https://www.paypal.com/donate/?hosted_button_id=A3CCNXTVYHUR2>.
Las donaciones no desbloquean funciones.

```
XCOM Save Editor\
├── gui\                       aplicación Python + recursos
│   ├── run_editor.py          lanzador
│   ├── assets\                icono (PNG/ICO)
│   ├── native\                xcom_lzo.dll + código fuente + build_native.bat
│   └── xcom_editor\           núcleo y ventana
│       ├── base_data.py       investigación, forja y construcción
│       ├── hangar_data.py     naves y Skyranger
│       ├── perks.py           árboles de habilidades
│       ├── donation.py        enlace de apoyo
│       └── locales\           traducciones ru/de/pl/fr
├── .github\FUNDING.yml        enlace de apoyo para el botón Sponsor
├── tests\                     pruebas del núcleo
├── docs\                      documentación técnica y legal
├── build_exe.py               empaquetado PyInstaller
├── build_exe.bat              atajo para Windows
├── README.md                  presentación principal (inglés)
├── README.es.md               presentación en español
├── README.ru.md               presentación en ruso
├── README.de.md               presentación en alemán
├── README.pl.md               presentación en polaco
├── README.fr.md               presentación en francés
├── LICENSE                    GPL-2.0
└── xcomsave (raíz)            código C++ original del fork
```

## Rutas de partidas

El juego guarda en:

```
%USERPROFILE%\Documents\My Games\XCOM - Enemy Unknown\XComGame\SaveData
%USERPROFILE%\Documents\My Games\XCOM - Enemy Within\XComGame\SaveData
```

La app sigue la carpeta real de Documentos si está redirigida (OneDrive,
`D:\...`, etc.). También puedes seleccionar otra carpeta a mano.

## Copias de seguridad

Antes de guardar se crea:

```
backups\<AAAAMMDD_HHMMSS>\<nombre de la partida>
```

Si la carpeta del proyecto no es escribible, se usa
`%LOCALAPPDATA%\XCOM Save Editor\backups`.

## Compilar el ejecutable

```bat
python -m pip install pyinstaller
python build_exe.py
```

Salida:

```
dist\XCOM_Save_Editor\XCOM_Save_Editor.exe
dist\XCOM_Save_Editor_portable.zip
```

## Publicar el repositorio

El remoto `upstream` apunta al proyecto original. Para publicar el fork:

```bash
git remote add origin https://github.com/<usuario>/<repo>.git
git push -u origin master
```

No subir:

- partidas (`save*`, `profile.bin`), copias de `backups\`;
- archivos del juego, localización, retratos, listas de objetos;
- `dist\`, `build\`, `tools\`, `__pycache__\`, `*.pyc`;
- datos personales de partidas o capturas con nombres reales.

Sí subir: código, documentación, licencia, fuente y binario del ayudante LZO,
pruebas y scripts de compilación.

## Recordatorios

- `XCOM_Save_Editor.exe` no está firmado: SmartScreen o un antivirus pueden
  pedir confirmación. Es un aviso normal de un binario nuevo sin firma.
- El editor no incluye material del juego; los nombres se leen de la instalación
  local cuando existe.
- Prueba siempre una partida táctica editada sobre una copia.
