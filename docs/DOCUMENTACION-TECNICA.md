# Documentación técnica

## 1. Formato de la partida

Una partida de XCOM: Enemy Unknown / Enemy Within es un archivo sin extensión
(`save1`, `save2`, …) con dos partes:

### 1.1 Cabecera (1024 bytes, sin comprimir)

| Campo | Tipo | Notas |
|---|---|---|
| version | int32 | `0x0f` EU, `0x10` EW, `0x13` EW Android |
| uncompressed_size | int32 | siempre 0 en la práctica |
| game_number | int32 | número de campaña |
| save_number | int32 | número de guardado |
| save_description | FString | texto del menú de carga |
| time | FString | fecha/hora |
| map_command | FString | p. ej. `open Command1?game=...` |
| tactical_save | int32 | 1 = misión en curso |
| ironman | int32 | 1 = ironman |
| autosave | int32 | 1 = autoguardado |
| dlc | FString | lista de DLC |
| language | FString | `INT`, `ESN`, `FRA`, … |
| compressed_crc | uint32 | CRC de todo el bloque comprimido |

Los FString usan un `int32` de longitud que **incluye el NUL**. Longitud
negativa = UTF-16LE (`-n` caracteres, incluido el NUL). Positiva = Latin-1.

En PC, la cabecera guarda en el offset 1016 la longitud CRC-ada y en 1020 el CRC
de la cabecera. En Android solo existe el CRC de los datos comprimidos.

El CRC es CRC-32/MPEG-2 (polinomio `0x04c11db7`, init `0xffffffff`, xorout
`0xffffffff`), no el CRC-32 reflejado de zlib.

### 1.2 Datos comprimidos (desde el byte 1024)

Los datos se dividen en bloques de como máximo **128 KiB sin comprimir**. Cada
bloque lleva una cabecera de 24 bytes:

```
uint32 magic      0x9e2a83c1
uint32 flags      0x00020000
int32  csize
int32  usize
int32  csize2      (repetido)
int32  usize2      (repetido)
bytes  lzo(csize)
```

En PC se usa LZO1X-1 (`lzo1x_1_compress` / `lzo1x_decompress_safe`). En Android
se usa zlib. Los bloques se concatenan; el tamaño total se obtiene sumando
`usize`.

## 2. Datos descomprimidos

```
int32 actor_count
actor_table[actor_count]
checkpoint_chunks[...]   (hasta EOF; en táctica, tras el primer bloque hay
                          datos desconocidos)
```

### 2.1 Tabla de actores

- **EU**: `count` entradas, cada una `FString class`, `int32 instance`.
  El nombre resultante es `class_(instance-1)`.
- **EW**: `count` entradas en parejas: `FString class`, `int32 instance`,
  `FString package`, `int32 0`. El nombre es `package.class_(instance-1)`.

### 2.2 Checkpoint chunk

```
int32 unknown_int1
FString game_type
FString "None"
int32 unknown_int2
int32 checkpoint_count
checkpoint[checkpoint_count]
int32 name_table_length
if > 0: name_table (count + entradas)
FString class_name
actor_table (formato EU/EW)
int32 unknown_int3
int32 actor_template_count
actor_template[...]
FString display_name
FString map_name
int32 unknown_int4
```

`name_table` contiene entradas `FString name`, 8 bytes cero, `int32 length`,
`length` bytes de datos. Es habitual en partidas tácticas y en algunas de EW.

`actor_template` es `FString actor_class_path`, **3 bytes de load params**,
`FString archetype_path` en las partidas retail analizadas. El lector C++
original leía 64 bytes y por eso fallaba con las tácticas.

### 2.3 Checkpoint

```
FString name
FString instance_name
float vector[3]
int32 rotator[3]
FString class_name
int32 property_length
propiedades...
FString "None"
int32 0
padding hasta property_length
int32 template_index
```

`property_length` incluye las propiedades, el terminador `None` + int32 y el
padding.

### 2.4 Propiedades

Cabecera común:

```
FString name
int32 0
FString type
int32 0
int32 size          tamaño del valor (sin esta cabecera)
int32 array_index   0; > 0 para arrays estáticos
```

Tipos:

- `IntProperty`: int32.
- `FloatProperty`: float32.
- `BoolProperty`: 1 byte; `size` declarado = 0; otro valor distinto de 0 = true.
- `StrProperty`: FString (posible UTF-16).
- `NameProperty`: FString + int32.
- `ObjectProperty`: EU int32; EW pareja `actor*2+1`, `actor*2` (`-1,-1` = null).
- `ByteProperty`: FString tipo de enum + int32 0 + (1 byte si tipo `None`; si no,
  FString valor + int32 número).
- `StructProperty`: FString nombre del struct + int32 0 + struct nativo o lista
  de propiedades + `None` + int32 0.
  - Structs nativos: `Vector2D` 8 bytes, `Vector`/`Rotator` 12,
    `Box` 25, `Color` 4.
- `ArrayProperty`: int32 `bound` + datos. Se distinguen por tamaño/heurística:
  - objetos: `bound*8 == data_size` (EW);
  - números: `bound*4 == data_size`;
  - strings/enums/structs: heurística sobre la primera entrada
    (`None`, FString, tipo de propiedad…).

Un **array estático** no existe como propiedad real: son propiedades repetidas
con el mismo nombre e `array_index` 0,1,2,… El parser las agrupa en
`StaticArrayProperty`. Algunas partidas retail omiten entradas por defecto y
empiezan en un índice mayor; el serializador conserva el índice original para no
corromperlas.

## 3. Partidas tácticas

Diferencias observadas en las 104 partidas tácticas de EU y la de EW:

1. La cabecera marca `tactical_save = 1`.
2. El primer bloque se puede leer con el mismo parser. Suele tener:
   - `game_type` = nombre del mapa de la misión;
   - `class_name` = `XComGame.XComTacticalGame`;
   - name table con objetivos/estado de la misión;
   - 55 plantillas de actores con **3 bytes** de load params.
3. Después del primer bloque hay una sección de estado de cientos de KB o varios
   MB que no está documentada. En las pruebas, el editor la conserva **byte a
   byte**.

Consecuencias para el editor:

- Los cambios numéricos son seguros: no cambian el tamaño del bloque y la
  sección desconocida no se mueve.
- Los cambios de texto que alteran la longitud pueden romper offsets internos de
  esa sección; el editor los bloquea en modo táctico.
- No se reconstruye el archivo completo en modo táctico: se aplican parches
  binarios sobre el payload y se recomprimen los bloques.

## 4. Arquitectura del editor

```
gui/xcom_editor/
  binary.py       Reader/Writer, CRC-32/MPEG-2
  lzo.py          wrapper ctypes de xcom_lzo.dll
  model.py        Header, Chunk, Checkpoint, Property, SaveFile
  parser.py       lectura completa + offsets absolutos
  serializer.py   serialización byte a byte del modelo
  saver.py        parches, compresión, CRC, backup y escritura atómica
  sections.py     vistas de alto nivel (soldados, objetos, países, unidades)
  paths.py        detección de carpetas y listado de partidas
  game_data.py    lectura opcional de localización del juego
  app.py          ventana Tkinter
  dialogs.py      diálogos de edición
  theme.py        tema visual
  util.py         rutas de app, backups y recursos
```

### 4.1 Dos modos de guardado

- **Parche**: para cambios de tamaño fijo (ints, floats, bools, enums, arrays de
  números). Se aplica el parche sobre el payload original y se recomprimen los
  bloques. Es el modo usado en partidas tácticas.
- **Reconstrucción**: para cambios que alteran longitudes (nombres, arrays,
  structs). Se serializa el modelo completo con `serializer.encode_raw()`.

El serializador se validó contra las 127 partidas EU y la táctica EW: produce
exactamente el mismo payload descomprimido que el archivo original. Eso permite
reconstruir sin miedo y, a la vez, detectar regresiones.

### 4.2 Verificación al guardar

1. Se crea la imagen nueva (parche o reconstrucción).
2. Se comprime en bloques de 128 KiB.
3. Se recalcula el CRC comprimido y el CRC de cabecera.
4. Se vuelve a parsear la imagen y se comprueba:
   - misma versión y tipo;
   - misma sección desconocida (táctica);
   - mismos bloques/checkpoints;
   - los parches aplicados.
5. Se copia el archivo original a `backups/<fecha>/`.
6. Se escribe en un temporal y se sustituye con `os.replace`.

## 5. Validación realizada

- 127 partidas EU parseadas: 0 fallos.
- 127 serializaciones exactas byte a byte.
- 127 reconstrucciones recomprimidas y reparseadas: 0 fallos.
- 23 partidas de geoscape reconstruidas y validadas con el `xcom2json.exe`
  original (implementación C++ independiente): 0 fallos.
- 1 partida táctica EW (Long War) parseada, serializada exacta y editada.
- Edición de dinero, soldados, objetos, países, estadísticas tácticas y textos
  (estrategia) probada.

## 6. Pendientes

- Probar una partida EW de geoscape en la batería local.
- Documentar la sección táctica desconocida y permitir editar unidades que solo
  viven allí.
- Catálogo de objetos por idioma si se encuentra la instalación del juego.
- Traducción de la interfaz al inglés.
- Firma de código del ejecutable (opcional).
