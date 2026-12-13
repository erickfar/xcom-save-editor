# Changelog

## 0.7.1 — 2026-12-13

### Cambiado

- Completadas las traducciones de la ventana Acerca de en ruso, alemán, polaco y
  francés.
- Sincronizados los READMEs traducidos con las funciones actuales: soldados,
  habilidades, Base y Hangar.
- Actualizada la estructura de `LEEME.md` y la documentación de desarrollo.

## 0.7.0 — 2026-12-13

### Añadido

- Pestaña **Hangar** con interceptores/Firestorms: indicativo, tipo, estado,
  PV actuales, arma asignada, bajas y resumen del Skyranger.
- Edición del indicativo, PV actuales y arma asignada de cada nave.
- Nombres de naves, armas y estados leídos de la instalación del juego.

## 0.6.0 — 2026-12-13

### Añadido

- La lista de soldados ordena por rango, equipamiento y estadísticas, y oculta
  por defecto a heridos, MIA y KIA. La casilla **Incluir heridos y bajas**
  permite verlos.
- Los reclutas sin clase pueden recibir una clase desde el diálogo; después se
  puede ajustar el rango y editar el árbol.
- El árbol de habilidades solo permite editar hasta el rango seleccionado; los
  rangos superiores quedan deshabilitados.

### Cambiado

- La pestaña Base muestra únicamente proyectos en curso. La investigación actual
  aparece como **Investigando**, no como investigada.
- Las tablas vacías y las ayudas explican que no hay proyectos activos.

## 0.5.2 — 2026-12-12

### Añadido

- Botón discreto **Apoyar** en la cabecera y diálogo de donación voluntaria por
  PayPal, sin ventanas automáticas al iniciar.
- Enlace de donación en los READMEs, indicando que la aplicación es gratuita y
  que las donaciones no desbloquean funciones.

## 0.5.1 — 2026-12-12

### Cambiado

- El panel de descripción de habilidades tiene altura fija: ya no desplaza el
  diálogo al pasar el cursor.
- En Base, los estados completados son de solo lectura; solo se editan las horas
  de proyectos activos para no romper dependencias, recursos ni la cola.
- Añadidas explicaciones por pestaña y un botón «¿Qué es esto?».

## 0.5.0 — 2026-12-12

### Añadido

- Árbol de habilidades por clase y rango en el diálogo de soldados, con una
  elección por rango y conservación de habilidades adicionales (genes, MEC,
  oficial).
- Pestaña **Base** con investigación, forja y construcción: estados y horas de
  proyectos activos; los estados completados son de solo lectura.
- Nombres de tecnologías, proyectos de forja e instalaciones leídos de la
  instalación del juego.

### Corregido

- Los elementos de arrays numéricos guardaban un desplazamiento incorrecto, lo
  que impedía editar `m_arrResearched`, el historial de la forja y otros arrays.
- Los diálogos largos se ajustan a la pantalla y el árbol de habilidades queda
  en la columna derecha para reducir el desplazamiento vertical.

## 0.4.0 — 2026-12-12

### Añadido

- Interfaz en **ruso, alemán, polaco y francés**, además de español e inglés.
- READMEs en ruso, alemán, polaco y francés, con selector de idioma común.
- Detección del idioma del sistema para los seis idiomas.

### Cambiado

- El selector de idioma muestra el nombre nativo de cada idioma.

## 0.3.0 — 2026-12-11

### Añadido

- Ordenación de la lista de guardados por columna (ranura, tipo, fecha de
  modificación o descripción), con fecha descendente por defecto.
- Edición de equipo en el diálogo de soldados de geoscape: armadura, pistola,
  armas grandes y objetos pequeños, con catálogo leído de la instalación del
  juego.
- Buscador en la pestaña Avanzado y explicación de para qué sirve.

### Cambiado

- La columna de fecha de la lista muestra la fecha de modificación del archivo.
- Etiquetas de PV más claras: «PV base (sin armadura)», «PV efectivos (con
  armadura)» y «PV mínimo registrado» (informativo, no editable).
- La pestaña «Datos» pasa a llamarse «Avanzado».
- El README principal del repositorio es ahora la versión en inglés, con enlace
  visible a la versión en español.

## 0.2.0 — 2026-12-08

### Añadido

- Interfaz en inglés, con selector de idioma en la cabecera y preferencia
  guardada entre ejecuciones.
- Nombres de rangos, clases y países de respaldo en inglés cuando el juego no
  está disponible.
- La localización del juego se elige según el idioma de la interfaz (`INT` para
  inglés, idioma de la partida para español).

### Cambiado

- El proyecto se consolida en una sola carpeta (`XCOM Save Editor`).
- Se retiraron artefactos de desarrollo y carpetas duplicadas.

## 0.1.0 — 2026-12-08

Primera versión funcional del fork con GUI.

### Añadido

- Núcleo Python para leer y escribir partidas de XCOM: Enemy Unknown y Enemy
  Within (geoscape y tácticas).
- Soporte de partidas tácticas: primer bloque editable y sección desconocida
  preservada byte a byte.
- Detección automática de la carpeta de partidas (incluida la redirección de
  Documentos).
- Interfaz Tkinter en español: lista de partidas, resumen, soldados, unidades
  tácticas, objetos, países y árbol de datos.
- Edición de dinero, científicos, ingenieros, soldados, estadísticas tácticas,
  objetos, países y propiedades genéricas.
- Guardado con backup automático, escritura atómica, CRC y verificación.
- Ayudante LZO nativo (minilzo) y empaquetado PyInstaller.
- Pruebas sintéticas y contra partidas reales.
- Documentación técnica, legal y de desarrollo.

### Cambiado

- Se eliminó `KNOWN.md` (contenía una tabla de nombres de objetos del juego) y se
  sustituyó por `docs/CAMPOS-CONOCIDOS.md`, que solo documenta identificadores de
  propiedades.

### Validación

- 127 partidas EU parseadas y serializadas de forma exacta.
- 23 partidas de geoscape reconstruidas y verificadas con el `xcom2json`
  original.
- Partida táctica EW (Long War) parseada, serializada y editada.
