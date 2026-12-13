# XCOM Save Editor

[English](README.md) | [Español](README.es.md) | [Русский](README.ru.md) | [Deutsch](README.de.md) | [Polski](README.pl.md) | **Français**

Éditeur graphique de sauvegardes pour **XCOM: Enemy Unknown** et **XCOM: Enemy
Within** (PC). C'est un fork de
[tracktwo/xcomsave](https://github.com/tracktwo/xcomsave) : la bibliothèque C++
d'origine reste comme référence et le cœur de l'éditeur ainsi que l'interface
graphique sont écrits en Python/Tkinter.

> Projet non officiel. XCOM et ses contenus appartiennent à leurs propriétaires
> respectifs. Ce dépôt ne contient aucun fichier de jeu, sauvegarde, portrait,
> texte de localisation ni autre matériel du jeu.

**Dépôt :** <https://github.com/erickfar/xcom-save-editor>  
**Téléchargement portable :** <https://github.com/erickfar/xcom-save-editor/releases/latest>

## État

- **Enemy Unknown (EU)** : testé avec **127 sauvegardes locales** (23 geoscape, 104
  tactiques). Le sérialiseur reproduit la charge utile décompressée octet par
  octet pour les 127.
- **Enemy Within (EW)** : format pris en charge ; testé avec une sauvegarde
  tactique EW.
- **Sauvegardes tactiques (en mission)** : prises en charge en mode sûr. Le
  premier bloc est modifiable ; la section finale non documentée est préservée
  telle quelle.

## Fonctionnalités

- **Détection automatique du dossier de sauvegardes**, y compris les dossiers
  Documents redirigés (OneDrive, un autre disque, etc.).
- Navigateur de sauvegardes avec emplacement, type (geoscape/tactique), **date de
  modification du fichier**, description et indicateurs ironman et sauvegarde
  automatique. Les colonnes se trient d'un clic et affichent par défaut les plus
  récentes en premier.
- **Modification de l'équipement des soldats** pour les soldats du geoscape :
  armure, pistolet, armes principales et petits objets, avec les noms lus depuis
  l'installation locale du jeu.
- **Résumé** avec fonds, scientifiques, ingénieurs, soldats, satellites et
  panique.
- **Soldats** : nom, surnom, grade, classe, état, PV de base, visée, volonté, XP,
  éliminations et missions. La liste est triée par puissance ; les blessés, MIA et
  KIA sont masqués par défaut.
- **Compétences** : arbre de classe par grade, une compétence par grade ; les grades
  supérieurs sont verrouillés et une classe peut être assignée à une recrue. Les
  compétences supplémentaires sont conservées.
- **Base** : uniquement les recherches, projets de fonderie et constructions en
  cours ; la recherche actuelle est marquée « En cours de recherche » et seules ses
  heures sont modifiables.
- **Hangar** : intercepteurs et Firestorms avec indicatif, type, état, PV, arme et
  résumé du Skyranger ; indicatif, PV et arme sont modifiables.
- **Unités tactiques** : soldats et aliens, PV de base/effectifs, visée, volonté,
  grade et XP.
- **Objets** : inventaire avec les noms lus depuis le jeu local et des quantités
  modifiables.
- **Pays** : financement, panique et état du satellite.
- **Avancé** : arborescence interne de la sauvegarde avec recherche, pour les
  propriétés sans vue dédiée. Inclut une aide contextuelle.
- **Enregistrement sûr** : copie de sécurité automatique, écriture atomique,
  recalcul du CRC et vérification par relecture avant de remplacer le fichier.
- Interface sombre en **espagnol, anglais, russe, allemand, polonais et
  français**, avec un sélecteur de langue instantané et une préférence
  enregistrée. Aucune dépendance Python tierce (Tkinter uniquement).

## Démarrage rapide

1. Décompressez `XCOM_Save_Editor_portable.zip` dans un dossier inscriptible.
2. Lancez `XCOM_Save_Editor.exe`.
3. L'application cherche aux emplacements habituels :
   - `Documents\My Games\XCOM - Enemy Unknown\XComGame\SaveData`
   - `Documents\My Games\XCOM - Enemy Within\XComGame\SaveData`
   - Si Documents est redirigé vers OneDrive ou un autre disque, le chemin réel
     est suivi.
4. Sélectionnez une sauvegarde, modifiez ce qu'il faut et cliquez sur
   **Enregistrer les modifications**.
5. Une copie de sécurité est créée dans `backups\<timestamp>\` avant
   l'écrasement.
6. Le sélecteur d'en-tête bascule entre **Español**, **English**, **Русский**,
   **Deutsch**, **Polski** et **Français** ; la préférence est conservée pour la
   prochaine exécution.

Vous pouvez aussi choisir le dossier manuellement avec **Choisir un dossier…**.

### Exécuter depuis les sources

```bash
python gui/run_editor.py
```

Prérequis : Python 3.9+ avec Tkinter (fourni avec l'installateur Windows
officiel). Aucun paquet n'est nécessaire pour lancer l'interface.

Facultatif :

```bash
python gui/run_editor.py --tab Soldiers "C:\path\to\SaveData\save10"
```

## Sauvegardes tactiques

Le format tactique n'a jamais été entièrement documenté par le projet d'origine.
Cet éditeur a constaté que :

- une grande section d'état non documentée suit le premier bloc de points de
  contrôle (souvent des centaines de Ko ou plusieurs Mo) ;
- les modèles d'acteurs stockent **3 octets** de paramètres de chargement, et non
  les 64 octets supposés par le lecteur C++ amont ;
- le premier bloc peut être lu et modifié sans risque.

Par sécurité :

- la section inconnue est préservée **octet par octet** ;
- les modifications numériques (PV, visée, XP, quantités, etc.) ne changent pas
  la taille du bloc et sont celles à privilégier ;
- les chaînes d'une sauvegarde tactique doivent conserver leur longueur ;
  l'éditeur prévient et bloque tout changement de longueur ;
- testez toujours une sauvegarde tactique modifiée sur une copie.

## Compilation

### Exécutable

```bash
python build_exe.py
```

Produit `dist/XCOM_Save_Editor/` et `dist/XCOM_Save_Editor_portable.zip`.
Nécessite PyInstaller :

```bash
python -m pip install pyinstaller
```

L'exécutable n'est pas signé. Windows SmartScreen ou un antivirus peut demander
une confirmation au premier lancement. Si vous préférez éviter cela, exécutez
depuis les sources ou compilez votre propre copie.

### Assistant LZO natif

La compression LZO est gérée par `gui/native/xcom_lzo.dll`, compilé à partir de
minilzo (la même bibliothèque qu'utilise xcomsave). Pour le recompiler sous
Windows avec Visual Studio :

```bat
cd gui\native
build_native.bat
```

Le code source (`xcom_lzo.c`) et la licence du projet d'origine sont inclus.

## Structure

```
XCOM Save Editor/
├── gui/
│   ├── run_editor.py          lanceur
│   ├── assets/                icône de l'application
│   ├── native/                assistant LZO et son code source
│   └── xcom_editor/
│       ├── app.py             fenêtre principale
│       ├── dialogs.py         boîtes de dialogue d'édition
│       ├── equipment.py       catalogue d'équipement des soldats
│       ├── parser.py          lecteur de sauvegardes
│       ├── model.py           modèle de données
│       ├── serializer.py      écriture complète du modèle
│       ├── saver.py           application des modifications, compression, CRC et enregistrement
│       ├── sections.py        vues de haut niveau
│       ├── paths.py           détection des dossiers
│       ├── game_data.py       noms lus depuis le jeu (facultatif)
│       └── theme.py           thème visuel
├── tests/                     tests du cœur
├── docs/                      documentation technique et juridique
├── xcom2json.cpp, xcomreader.cpp, xcomwriter.cpp, …
│                              code C++ d'origine du fork (référence)
└── build_exe.py               empaquetage PyInstaller
```

## Tests

```bash
python tests/test_core.py -v
```

Les tests synthétiques s'exécutent sur n'importe quelle machine. Les tests sur
sauvegardes réelles s'exécutent quand le dossier de sauvegardes existe (ou si
`XCOM_SAVE_DIR` est défini).

## Limites

- Pas de prise en charge de **XCOM 2** ni de **War of the Chosen** (format
  différent).
- La section tactique inconnue est préservée, pas modifiée.
- Les noms d'objets ne sont pas inclus : ils sont lus depuis l'installation
  locale du jeu lorsqu'elle est disponible. Sans le jeu, les identifiants sont
  affichés.
- Le catalogue d'équipement a été calibré avec des sauvegardes d'Enemy Unknown.
  Dans Enemy Within, certains identifiants d'objets peuvent différer.
- Les noms des unités aliens proviennent de l'identifiant de classe stocké dans
  la sauvegarde, et non des textes du jeu.

## Soutenir le projet

L'éditeur est gratuit et le restera. S'il vous est utile, vous pouvez soutenir son développement par un don facultatif via PayPal :

<https://www.paypal.com/donate/?hosted_button_id=A3CCNXTVYHUR2>

Les dons sont facultatifs et ne débloquent aucune fonctionnalité. Ils aident à financer la maintenance, les améliorations de l’éditeur et d’autres outils.

## Crédits et licence

- [tracktwo/xcomsave](https://github.com/tracktwo/xcomsave) et ses contributeurs :
  format, lecteur/écrivain C++ d'origine et utilitaires JSON.
- minilzo (Markus Oberhumer) pour la compression LZO.
- Cœur Python et interface graphique par ce fork.

Distribué sous **GPL-2.0** (voir [LICENSE](LICENSE)). Aucun matériel du jeu n'est
inclus. Voir [docs/AVISO-LEGAL.md](docs/AVISO-LEGAL.md).

---

[English](README.md) · [Español](README.es.md) · [Русский](README.ru.md) · [Deutsch](README.de.md) · [Polski](README.pl.md) · **Français**
