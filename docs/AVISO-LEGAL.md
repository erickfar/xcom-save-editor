# Aviso legal y de seguridad

## Proyecto no oficial

Este editor no está afiliado ni respaldado por 2K Games, Firaxis Games ni
Take-Two Interactive. **XCOM**, **Enemy Unknown** y **Enemy Within** son marcas
de sus respectivos titulares. El proyecto es una herramienta de interoperabilidad
para partidas guardadas.

## Material del juego

El repositorio **no incluye**:

- archivos del juego (`.upk`, `.int`, `.esn`, ejecutables, etc.);
- partidas guardadas, perfiles, retratos o capturas con datos reales;
- listas de nombres de objetos, clases, rangos o países extraídas del juego;
- claves, certificados o credenciales de terceros.

La aplicación puede **leer** los archivos de localización de una instalación
legítima del juego para mostrar nombres familiares. Esa lectura ocurre en el
equipo del usuario; esos archivos no se copian ni se redistribuyen.

## Partidas y copias de seguridad

- Editar una partida puede corromperla o hacer que el juego no la cargue.
- El editor crea una copia de seguridad antes de sobrescribir y verifica el
  archivo releyéndolo, pero **no puede garantizar** que el juego acepte todos los
  cambios.
- Las partidas tácticas contienen una sección desconocida que se conserva byte a
  byte; aun así, prueba los cambios en una copia.
- Usa el editor bajo tu propia responsabilidad.

## Licencia y código de terceros

El proyecto se distribuye bajo **GPL-2.0**. El código C++ original de
`xcomsave` es de tracktwo y colaboradores, también bajo GPL-2.0. El ayudante LZO
se compila a partir de minilzo, de Markus F. X. J. Oberhumer, bajo la licencia
LZO/GPL del proyecto original.

Consulta `LICENSE` y `NOTICE`.

## Antivirus y SmartScreen

El ejecutable de Windows no está firmado digitalmente. Es habitual que
SmartScreen, Windows Defender o un antivirus comercial muestren una advertencia
la primera vez que se ejecuta un binario nuevo. Si no quieres aceptar ese riesgo,
ejecuta la aplicación desde el código fuente o compila tu propia copia con
`build_exe.py`.
