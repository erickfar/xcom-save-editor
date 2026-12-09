# Campos conocidos de la partida

Esta lista contiene **nombres de propiedades** (identificadores internos del
juego), no textos ni recursos del juego. Sirve para orientarse en el árbol de
datos.

## Geoscape

| Dato | Checkpoint | Propiedad |
|---|---|---|
| Dinero | `XComStrategyGame.XGHeadQuarters` | `m_iCash` |
| Científicos | `XComStrategyGame.XGFacility_Labs` | `m_iNumScientists` |
| Ingenieros | `XComStrategyGame.XGFacility_Engineering` | `m_iNumEngineers` |
| Inventario | `XComStrategyGame.XGStorage` | `m_arrItems` |
| Archivo histórico | `XComStrategyGame.XGStorage` | `m_arrItemArchives` |
| Países | `XComStrategyGame.XGCountry` | `m_iFunding`, `m_iPanic`, `m_bSatellite` |
| Nombre del país | `XComStrategyGame.XGCountry` → `m_kTCountry` | `strName` |
| Soldados | `XComStrategyGame.XGStrategySoldier` | ver abajo |

### Soldado (geoscape)

- `m_kSoldier.strFirstName`, `strLastName`, `strNickName`
- `m_kSoldier.iRank`, `iXP`, `iPsiXP`, `iPsiRank`, `iNumKills`
- `m_kChar.aStats` (array estático; índice 0 = PV, 1 = puntería, 7 = voluntad)
- `m_kChar.eClass` (clase)
- `m_iNumMissions`, `m_iTurnsOut`, `m_bMIA`, `m_strKIAReport`
- `m_iEnergy`, `m_iHQLocation`

## Táctica

| Dato | Checkpoint | Propiedad |
|---|---|---|
| Unidad | `XComGame.XGUnit` | `m_aCurrentStats`, `m_iLowestHP`, `m_kCharacter` |
| Soldado | `XComGame.XGCharacter_Soldier` | `m_kSoldier`, `m_kChar` |
| Datos de combate | `XComGame.XComConstantCombatData` | estado de la unidad |
| Turno | `XComGame.XGPlayer` | `m_iTurn` |

`m_kCharacter` es una referencia (índice de la tabla de actores) al checkpoint
del personaje. El editor la resuelve para emparejar cada unidad con su soldado o
alienígena.

## Nombres de objetos

El array `m_arrItems` se indexa por el enumerado interno de objetos. En lugar de
incluir una tabla de nombres en el repositorio, la app lee la localización de la
instalación del juego (`XComGame\Localization\<idioma>`) cuando está disponible.
Si no la encuentra, muestra el índice o el identificador.
