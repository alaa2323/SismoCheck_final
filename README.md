# SismoCheck — évaluation du risque sismique d'un bâtiment

Application web à base de règles (Rule-Based Classification, ECA) : Python/Flask, SQLite, Bootstrap, API REST.

## Lancer l'application (Windows, PyCharm)
1. Extraire le zip, puis dans PyCharm : **File > Open** et choisir le dossier `seismic_app` (celui qui contient `app.py`).
2. Dans le Terminal de PyCharm :
```
python -m pip install -r requirements.txt
python app.py
```
3. Ouvrir http://127.0.0.1:5000

Compte administrateur créé au premier lancement : `admin` / `admin123`. Changez-le dans **Mon compte**, ou définissez `ADMIN_PASSWORD` avant le premier lancement.
Une connexion Internet est nécessaire pour l'affichage complet (Bootstrap, icônes, Chart.js, police).

## Données de démonstration (soutenance)
```
python seed_demo.py
```
Crée 6 comptes (mot de passe `demo123`) : `manager` (Domain_EXPERT), `itadmin` (IT-ADMIN), `client1` et `client2` (USER), `aiexpert` (AI-EXPERT), `expertai` (D_EXPERT+AI), et 40 évaluations réparties sur 30 jours (zones sécurisées et exposées).

## Rôles
| Rôle (libellé affiché) | Peut |
|---|---|
| USER | Évaluer un bâtiment, voir/supprimer ses évaluations, imprimer un rapport PDF |
| Domain_EXPERT | Gérer les règles et les zones, voir statistiques et toutes les évaluations, évaluer |
| IT-ADMIN | Gérer comptes et rôles, voir statistiques et toutes les évaluations |
| AI-EXPERT | Proposer des règles apprises par l'IA (page **IA**), évaluer, voir statistiques et toutes les évaluations |
| D_EXPERT+AI | Cumule Domain_EXPERT et AI-EXPERT : propose, modifie et active les règles |
| Administrateur | Tout (seul à attribuer le rôle Administrateur) |

Les comptes créés depuis la page d'inscription sont des USER ; l'IT-ADMIN ou l'administrateur change les rôles depuis **Utilisateurs**.

## Règles apprises (IA)
`python train_ai.py` apprend un arbre de décision sur le dataset du séisme du Népal (*Richter's Predictor*) et écrit `ai_model.json`.
- Fichier attendu : `data/Earthquake_train.csv` (156 360 bâtiments, colonne `damage_grade`). Le dossier `data/` n'est pas versionné. Le script accepte aussi les deux fichiers `train_values.csv` et `train_labels.csv`.
- Il retire les âges aberrants (901 bâtiments à 200 ans ou plus), puis utilise 155 459 bâtiments, l'âge et le nombre d'étages.
- Résultat : 3 règles (IA01 et IA02 « moyen », IA03 « eleve »), précision équilibrée 0,46.
- Bibliothèques : `python -m pip install -r requirements-ai.txt` (seulement pour entraîner ; l'application lit juste `ai_model.json`, déjà fourni).

Dans l'application, l'AI-EXPERT clique sur **Proposer ces règles** : elles sont enregistrées **désactivées** ; un expert (Domain_EXPERT ou D_EXPERT+AI) les vérifie, les modifie et les active.

Limites à dire au professeur : le modèle est faible (précision équilibrée 0,46, hasard = 0,33) ; seulement 44 % des bâtiments du groupe d'IA03 (« eleve ») le sont vraiment ; il ne voit que l'âge et le nombre d'étages ; les données viennent du Népal et ne sont pas validées pour l'Algérie.

## Scénario de démonstration (5 minutes)
1. `python seed_demo.py`, puis `python app.py` et http://127.0.0.1:5000.
2. `aiexpert` / `demo123` : menu **IA** > **Proposer ces règles** (3 règles désactivées). La page **Règles** est refusée (403).
3. `expertai` / `demo123` : **Règles** > modifier IA03 (niveau « moyen », 15 points) > **Activer**.
4. `client1` / `demo123` : **Nouvelle évaluation**, zone **Chlef**, bâtiment de 1975 à 4 étages, autres critères sains : *Risque moyen*, indice 15, règle IA03. Avec l'année 2022 : *Risque faible*.
5. Zone **Tamanrasset** (sécurisée) : résultat direct « faible », les critères du bâtiment ne sont pas demandés.
6. `manager`, `itadmin` : tableau de bord et gestion des zones, des règles, des utilisateurs.

## Docker
```
docker build -t sismocheck .
docker run --rm -p 3000:3000 -e SECRET_KEY=une-longue-chaine -e ADMIN_PASSWORD=mot-de-passe-fort sismocheck
```
Puis http://localhost:3000. Les extraits de pipeline pour Vercel (CD) et Docker/ACR sont dans `phase2/`.

## Fonctionnalités
- **Évaluation en deux étapes** : (1) le client choisit la **zone** ; si elle est sécurisée (non exposée aux séismes), le bâtiment n'est pas évalué et le risque est « faible » ; (2) si elle est exposée (Tokyo, Chlef…), il décrit le bâtiment et les règles s'appliquent.
- Table des **zones** gérée par le Domain-Manager (page **Zones** ou API `/api/zones`).
- Formulaire de 12 champs, classification faible / moyen / élevé et indice de risque sur 100.
- 12 règles ECA par défaut (Python), modifiables dans l'interface ou par l'API.
- Tableau de bord : cartes, graphique sur 30 jours, jauge de répartition, règles les plus déclenchées.
- Historique avec recherche et filtre, suppression, impression en PDF (bouton **Imprimer / PDF**).
- API REST (voir `docs/04_API.md`), sécurité : CSRF, limitation des tentatives de connexion, mots de passe hachés.

## Tests
```
python -m unittest discover -s tests -v
```
62 tests : moteur de règles, zones et parcours en deux étapes, règles IA, pages web, permissions, API, migration d'ancienne base.

## Structure
| Fichier | Rôle |
|---|---|
| `app.py` | Routes de l'interface web |
| `api.py` | API REST (Blueprint) |
| `engine.py` | Moteur de règles ECA, champs, score |
| `default_rules.py` | 12 règles par défaut (format ECA, données) |
| `default_zones.py` | Zones par défaut (exemples à valider) |
| `train_ai.py` | Entraîne l'arbre de décision et écrit `ai_model.json` (règles proposées) |
| `Dockerfile`, `phase2/` | Image Docker et extraits de pipeline (Vercel, ACR) |
| `services.py` | Logique métier partagée (évaluations, règles, statistiques) |
| `security.py` | Rôles, permissions, CSRF, limitation des tentatives |
| `database.py` | Schéma SQLite, migrations, données initiales |
| `templates/`, `static/` | Pages et style |
| `tests/` | Tests unitaires |
| `docs/` | Architecture + UML, règles ECA, user stories, API |
| `azure-pipelines.yml` | Pipeline Azure DevOps (tests automatiques) |

## Variables d'environnement (facultatives)
`SECRET_KEY` (clé de session), `ADMIN_PASSWORD` (mot de passe admin initial), `DATABASE` (chemin de la base), `FLASK_DEBUG=1` (rechargement automatique pendant le développement).

## Module IA (bouton « Modèles »)
Rôles AI-EXPERT et D_EXPERT+AI. `pip install -r requirements.txt`, puis `python app.py`. `python ml.py` recalcule les résultats sur tout le dataset (datasets/).
