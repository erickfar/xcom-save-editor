# Changelog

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
