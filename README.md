# CV en ligne sur Azure : Cloud Resume Challenge

Mon CV publié sur Internet, avec un compteur de visites qui passe par une API serverless en Python et une base NoSQL, entièrement hébergé sur Microsoft Azure.

**Voir le CV en ligne : [stcvmc2611.z9.web.core.windows.net](https://stcvmc2611.z9.web.core.windows.net/)**

## Architecture

```
Navigateur du visiteur
   │ 1. charge index.html, style.css, compteur.js
   ▼
Azure Blob Storage — site web statique (conteneur $web)
   │
   │ 2. compteur.js appelle POST /api/visites (autorisé par CORS)
   ▼
Azure Functions — Python 3.12, plan Flex Consumption
   │ 3. lit la fiche, ajoute 1, enregistre avec contrôle de l'ETag
   ▼
Azure Table Storage — table "compteur"
   │
   │ 4. renvoie {"visites": N}
   ▼
« Ce CV a été consulté N fois. »
```

Toutes les ressources sont dans un seul groupe de ressources, dans la région Canada Central.

## Technologies

| Rôle | Service ou outil |
| --- | --- |
| Hébergement du site | Azure Blob Storage, site web statique, HTTPS, TLS 1.2 minimum |
| API | Azure Functions, Python 3.12, plan Flex Consumption (serverless) |
| Base de données | Azure Table Storage (NoSQL) |
| Front-end | HTML, CSS, JavaScript (`fetch`) |
| Tests | pytest, avec une fausse table en mémoire |
| Outils | Azure CLI, Azure Functions Core Tools, Git, GitHub |

## Choix techniques

**Aucune visite perdue, grâce à la concurrence optimiste.**
Si deux personnes ouvrent le CV au même instant, elles peuvent lire le même nombre et écrire le même résultat : une visite serait écrasée. La fonction écrit donc sous condition, avec l'ETag de la fiche (`IfNotModified`). Si un autre visiteur a écrit entre-temps, Azure refuse l'écriture (code 412) et la fonction recommence, jusqu'à 5 fois.

**Table Storage plutôt que Cosmos DB.**
Le projet prévoyait Cosmos DB, mais la création de nouveaux comptes était refusée pour cause de forte demande dans les régions Canada Central et Canada East. J'ai choisi Azure Table Storage, dans le compte de stockage déjà utilisé pour le site : même modèle NoSQL (clé de partition, clé de ligne), aucune ressource de plus, et un coût négligeable. La bibliothèque utilisée, `azure-data-tables`, fonctionne aussi avec Cosmos DB en API Table.

**Plan Flex Consumption.**
Le plan Consommation sur Linux ne reçoit plus de nouveautés et sera retiré en 2028 : l'API utilise directement le plan Flex Consumption.

**Sécurité.**
- Aucun secret dans le code : la chaîne de connexion est lue dans une variable d'environnement (`TABLES_CONNECTION`), fournie par les paramètres de l'application dans Azure et par `local.settings.json` en local, fichier exclu de Git.
- CORS limité à l'adresse du CV : un autre site ne peut pas appeler l'API depuis le navigateur de ses visiteurs.
- Les erreurs détaillées restent dans les journaux ; le visiteur reçoit un message générique.

## Structure du projet

```
cloud-resume-azure/
├── site/
│   ├── index.html          le contenu du CV
│   ├── style.css           sa mise en forme, adaptée aux téléphones
│   └── compteur.js         appelle l'API et affiche le nombre de visites
└── api/
    ├── function_app.py     la fonction du compteur
    ├── requirements.txt    les bibliothèques de la fonction
    ├── requirements-dev.txt les outils de développement (pytest)
    ├── host.json           la configuration de la Function App
    ├── pytest.ini          la configuration des tests
    └── tests/
        └── test_compteur.py
```

## Tests

Les tests vérifient la logique du compteur avec une fausse table en mémoire, sans Azure ni réseau. Ils couvrent la première visite, une visite ordinaire, des visites simultanées (conflits d'ETag) et l'abandon après trop de conflits.

```powershell
cd api
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -v
```

## Lancer l'API en local

1. Créer `api/local.settings.json` avec la chaîne de connexion du compte de stockage dans `TABLES_CONNECTION`.
2. Lancer `func start` dans le dossier `api`.
3. Ouvrir `http://localhost:7071/api/visites`.

## Prochaines améliorations

- Remplacer la chaîne de connexion par une identité managée, pour n'avoir aucun secret.
- Ajouter un tableau de bord et des alertes avec Application Insights.
- Décrire l'infrastructure en code avec Terraform.
- Déployer automatiquement avec GitHub Actions, après le passage des tests.

## Auteure

Marjorie Cherchab — développeuse cloud junior, Montréal
[GitHub](https://github.com/marjorie1218) · [LinkedIn](https://www.linkedin.com/in/marjorie-cherchab-41b85b1ab/)