# Déploiement obligatoire sur Dokploy

Ce projet doit être déployé depuis la **racine du dépôt GitHub**. Le fichier `Dockerfile` doit rester à la racine, avec `app.py`, `requirements.txt`, `index.html`, `app.js` et `styles.css`.

## 1. Création de l’application

1. Dans Dokploy, créez une nouvelle application.
2. Connectez le dépôt GitHub contenant ce projet.
3. Sélectionnez la branche principale, généralement `main`.
4. Choisissez **Dockerfile** comme méthode de construction.
5. Le chemin du Dockerfile est : `./Dockerfile`.
6. Le port interne de l’application est : `5000`.

## 2. Variables d’environnement obligatoires

Ajoutez ces variables dans Dokploy. N’ajoutez jamais un vrai fichier `.env` au dépôt GitHub.

```env
PORT=5000
SECRET_KEY=UNE_CLE_LONGUE_ALEATOIRE_ET_SECRETE
ADMIN_NAME=Administrateur Beinventoryspace
ADMIN_EMAIL=VOTRE_ADRESSE_EMAIL_ADMIN
ADMIN_PASSWORD=VOTRE_MOT_DE_PASSE_ADMIN_FORT
ADMIN_SECRET=VOTRE_REPONSE_SECRETE
RESET_ADMIN_ON_START=false
DATABASE_URL=postgresql://UTILISATEUR:MOT_DE_PASSE@HOTE:5432/NOM_BASE
SESSION_COOKIE_SECURE=true
```

### Attention à `RESET_ADMIN_ON_START`

- Laissez `false` en fonctionnement normal.
- Mettez temporairement `true` uniquement pour forcer la réinitialisation du mot de passe administrateur avec la valeur de `ADMIN_PASSWORD`.
- Après le redéploiement et la connexion réussie, remettez immédiatement `false`.

## 3. Base PostgreSQL

Créez une base PostgreSQL dans Dokploy ou utilisez une base externe. Copiez son URL complète dans `DATABASE_URL`.

Exemple de format :

```text
postgresql://utilisateur:mot_de_passe@serveur:5432/beinventoryspace
```

N’utilisez pas `localhost` dans `DATABASE_URL` lorsque PostgreSQL est dans un autre conteneur. Utilisez le nom d’hôte fourni par Dokploy.

## 4. Domaine et HTTPS

1. Ajoutez votre domaine dans Dokploy.
2. Pointez l’enregistrement DNS `A` vers l’adresse IP publique du VPS.
3. Activez le certificat HTTPS dans Dokploy.
4. Conservez `SESSION_COOKIE_SECURE=true` lorsque le domaine fonctionne en HTTPS.

## 5. Vérification après déploiement

Ouvrez :

```text
https://votre-domaine.com/health
```

La réponse attendue est :

```json
{"app":"Beinventoryspace","status":"ok"}
```

Ensuite, ouvrez la page principale et connectez-vous avec l’adresse définie dans `ADMIN_EMAIL` et le mot de passe défini dans `ADMIN_PASSWORD`.

## 6. En cas de Bad Gateway

Vérifiez dans cet ordre :

1. Les journaux de construction et d’exécution Dokploy.
2. Le port interne `5000`.
3. La présence de toutes les variables obligatoires.
4. La validité de `DATABASE_URL`.
5. L’accès de PostgreSQL depuis le conteneur de l’application.
6. Le résultat de la route `/health`.
