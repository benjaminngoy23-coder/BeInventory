# Beinventoryspace

Application web professionnelle de gestion de stock, ventes, dépenses, budgets, caisses, fournisseurs, rapports et espace social.

## Fichiers essentiels à conserver à la racine

```text
Dockerfile
README.md
README_DOKPLOY_OBLIGATOIRE.md
LICENSE
app.py
docker-compose.yml
nixpacks.toml
requirements.txt
index.html
app.js
styles.css
manifest.json
sw.js
assets/
```

Les fichiers `index.html`, `app.js`, `styles.css`, `manifest.json`, `sw.js` et le dossier `assets` sont indispensables au fonctionnement de l’interface. Ne déposez donc pas uniquement les fichiers Python et Docker.

## Dépôt sur GitHub

1. Décompressez le ZIP.
2. Ouvrez le dossier `Beinventoryspace_GITHUB_DOKPLOY_READY`.
3. Sélectionnez **le contenu du dossier**, pas le dossier parent.
4. Envoyez tous les fichiers à la racine du dépôt GitHub.
5. Vérifiez que `Dockerfile` et `app.py` sont visibles directement sur la première page du dépôt.
6. Ne publiez jamais de fichier `.env`, de base `*.db`, de mot de passe ou de clé secrète.

## Lancement local avec Docker Compose

1. Copiez `.env.example` vers `.env`.
2. Remplacez toutes les valeurs d’exemple par vos propres valeurs.
3. Lancez :

```bash
docker compose up --build -d
```

4. Ouvrez :

```text
http://127.0.0.1:5000
```

5. Test de santé :

```text
http://127.0.0.1:5000/health
```

Pour arrêter :

```bash
docker compose down
```

Les données PostgreSQL sont conservées dans le volume Docker `postgres_data`.

## Lancement local sans Docker

```bash
python -m venv .venv
```

Sous Windows :

```powershell
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Sous Linux/macOS :

```bash
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Sans `DATABASE_URL`, l’application utilise SQLite pour les tests locaux.

## Déploiement Dokploy

Lisez obligatoirement [`README_DOKPLOY_OBLIGATOIRE.md`](README_DOKPLOY_OBLIGATOIRE.md) avant le déploiement.

Configuration principale :

- Méthode de construction : `Dockerfile`
- Dockerfile : `./Dockerfile`
- Port interne : `5000`
- Route de santé : `/health`
- Base recommandée : PostgreSQL

## Sécurité

- `.env` est exclu par `.gitignore` et `.dockerignore`.
- Définissez un mot de passe administrateur fort dans Dokploy.
- Gardez `RESET_ADMIN_ON_START=false` après la première configuration.
- Utilisez `SESSION_COOKIE_SECURE=true` en production avec HTTPS.


## Licence

Ce projet est distribué sous une **licence propriétaire — tous droits réservés**.
La présence du code sur GitHub n’autorise pas sa copie, sa modification, son
déploiement, sa redistribution ou sa revente. Consultez le fichier [`LICENSE`](LICENSE)
avant toute utilisation.

Copyright © 2026 Benjamin Ngoy.
