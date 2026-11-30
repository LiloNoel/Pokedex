# Pokédex

Une petite application web Django qui présente les 251 premiers Pokémon dans une interface inspirée d’un Pokédex : recherche dans la liste, fiche détaillée, types, statistiques et cri lorsqu’il est disponible.

Les données affichées par les pages sont récupérées depuis [PokéAPI](https://pokeapi.co/). Le projet inclut également une base de données SQLite et une commande Django permettant d’importer des espèces, leurs types et une sélection de capacités.

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Installation](#installation)
- [Lancement](#lancement)
- [Importer les données en base](#importer-les-données-en-base)
- [Documentation technique](#documentation-technique)
- [Tests et vérifications](#tests-et-vérifications)
- [Dépannage](#dépannage)

## Fonctionnalités

- Affichage des Pokémon numérotés de 1 à 251, avec leur nom et leur sprite.
- Recherche instantanée par nom dans la liste (filtrage côté navigateur).
- Fiche détaillée avec types, taille, poids, expérience de base, talents, statistiques et cri si PokéAPI en fournit un.
- Création et gestion d’équipes sans compte, avec jusqu’à cinq Pokémon distincts par équipe.
- Combats au tour par tour entre équipes complètes, contre un autre joueur sur le même navigateur ou contre une IA.
- Import des Pokémon dans SQLite via une commande Django, nécessaire pour composer les équipes.
- Interface HTML/CSS responsive, avec feuilles de style dédiées dans `dex/static/dex/`.

La liste et les fiches sont alimentées directement par PokéAPI à l’affichage. La page des équipes utilise les Pokémon stockés localement : exécutez la commande d’import ci-dessous après les migrations pour pouvoir les sélectionner.

## Installation

### Prérequis

- Python **3.12 ou supérieur**.
- Une connexion Internet pour installer les dépendances et utiliser PokéAPI.
- [uv](https://docs.astral.sh/uv/) (recommandé) ou `pip`.

Depuis la racine du dépôt :

```bash
uv sync
```

Cette commande installe les dépendances décrites dans `pyproject.toml` et crée l’environnement virtuel du projet.

<details>
<summary>Installation avec pip</summary>

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Sous Windows (PowerShell), activez l’environnement avec `.venv\Scripts\Activate.ps1`.

</details>

## Lancement

Les commandes Django s’exécutent depuis le dossier `Pokedex/`, où se trouve `manage.py`.

```bash
cd Pokedex
uv run python manage.py migrate
uv run python manage.py runserver
```

Ouvrez ensuite **http://127.0.0.1:8000/dex/**. Le préfixe `/dex/` fait partie de l’URL : aucune page n’est actuellement configurée à la racine `/`.

Si vous avez activé l’environnement virtuel avec pip, remplacez `uv run python` par `python`.

## Importer les données en base

Depuis `Pokedex/`, lancez :

```bash
uv run python manage.py import_pokemons
```

La commande parcourt les identifiants 1 à 251, crée ou met à jour les espèces et leurs types, puis récupère jusqu’à dix capacités par Pokémon lorsqu’elles ne sont pas déjà présentes. L’import dépend de PokéAPI et peut donc prendre du temps. La base SQLite est créée dans `Pokedex/db.sqlite3` après les migrations.

## Documentation technique

### Technologies

| Composant | Rôle |
| --- | --- |
| Python 3.12+ | Langage de l’application |
| Django 6.1.3+ | Serveur web, routage, modèles et commande de gestion |
| SQLite | Stockage local par défaut |
| Requests | Appels HTTP vers PokéAPI |
| HTML / CSS / JavaScript | Pages, styles et recherche dans la liste |

### Organisation du dépôt

```text
.
├── pyproject.toml             # Métadonnées et dépendances Python
├── README.md
└── Pokedex/
    ├── manage.py              # Point d’entrée des commandes Django
    ├── Pokedex/
    │   ├── settings.py        # Configuration Django et SQLite
    │   └── urls.py            # Routage du projet
    └── dex/
        ├── models.py          # Modèles Type, Move et PokemonSpecies
        ├── views.py           # Liste et fiche Pokémon
        ├── urls.py            # Routes de l’application
        ├── templates/         # index.html et details.html
        ├── static/dex/        # Feuilles de style
        └── management/commands/
            └── import_pokemons.py
```

### Routes

| Méthode | URL | Fonction |
| --- | --- | --- |
| GET | `/dex/` | Liste des Pokémon 1 à 251 |
| GET | `/dex/detail/<id>/` | Fiche du Pokémon correspondant à l’identifiant |
| GET, POST | `/dex/teams/` | Affichage et création d’équipes |
| POST | `/dex/teams/<id>/members/add/` | Ajout d’un Pokémon à une équipe |
| POST | `/dex/teams/<id>/members/<member_id>/remove/` | Retrait d’un Pokémon |
| POST | `/dex/teams/<id>/delete/` | Suppression d’une équipe sans combat associé |
| GET, POST | `/dex/battles/` | Lancement et liste des combats |
| GET | `/dex/battles/<id>/` | État d’un combat |
| POST | `/dex/battles/<id>/attack/` | Action du tour courant |
| GET | `/admin/` | Interface d’administration Django |

### Modèles locaux

- **`Type`** : nom unique d’un type Pokémon.
- **`Move`** : nom, type, puissance, précision et PP d’une capacité. Puissance et précision peuvent être absentes.
- **`PokemonSpecies`** : identifiant Pokédex, données générales, statistiques de base et relation plusieurs-à-plusieurs avec `Type`.
- **`Team`** et **`TeamMember`** : équipe sans compte propriétaire et composition ordonnée de cinq Pokémon au maximum, sans doublons.
- **`Battle`** et **`BattlePokemon`** : équipes participantes, mode, tour, état, vainqueur et points de vie persistés des Pokémon pour chaque combat.

Les combats utilisent une attaque simple dont les dégâts sont calculés à partir des statistiques d’attaque et de défense. Les Pokémon d’une équipe combattent dans l’ordre ; le suivant entre automatiquement lorsque le précédent est K.O. Les capacités détaillées de PokéAPI ne sont pas utilisées dans cette première version.

Les modèles sont déclarés dans `Pokedex/dex/models.py`. Après toute modification de modèle, créez et appliquez les migrations depuis `Pokedex/` :

```bash
uv run python manage.py makemigrations
uv run python manage.py migrate
```

### Configuration et dépendances externes

- Paramètres du projet : `Pokedex/Pokedex/settings.py`.
- Base par défaut : `Pokedex/db.sqlite3`.
- Les pages nécessitent l’accès à `pokeapi.co` ; les sprites sont servis depuis le dépôt public des sprites PokéAPI sur GitHub.
- Les polices de caractères sont chargées depuis Google Fonts.
- `DEBUG` est activé dans la configuration fournie : elle convient au développement local, **pas à un déploiement en production**. Avant tout déploiement, configurez notamment une clé secrète privée, `DEBUG=False`, `ALLOWED_HOSTS`, les paramètres HTTPS et la gestion des fichiers statiques selon l’environnement.

## Tests et vérifications

Depuis `Pokedex/` :

```bash
uv run python manage.py check
uv run python manage.py test
```

On lance une base de données SQLite3 où toutes les données de tests sont persistées. 
La base est ensuite supprimée.

## Dépannage

- **Page introuvable à `/`** : utilisez `/dex/`, l’application est montée sous ce préfixe.
- **Erreur lors du chargement d’une page Pokémon** : vérifiez la connexion Internet et la disponibilité de PokéAPI.
- **Styles ou images distants absents** : les sprites et les polices sont servis par des services externes ; leur indisponibilité n’empêche pas nécessairement le reste de la page de fonctionner.
- **Base locale manquante ou tables absentes** : depuis `Pokedex/`, exécutez `uv run python manage.py migrate`.

## Axes d'amélioration

Il reste de nombreuses possibilités d'amélioration. 
- Faire des combats avec les attaques des pokémons 
- Ajouter une notion d'évolution des pokémons
- Gérer des comptes 
- Ajouter le reste des pokémons existants 
- Système de cache si l'API n'est pas disponible
- Rendre le pokédex accessible dans plusieurs langues