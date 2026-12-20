# GearShare

Plateforme de prêt de matériel entre étudiants : on publie le matériel qu'on veut prêter, on
cherche un objet, on demande à l'emprunter sur des dates, le propriétaire accepte ou refuse, puis
l'emprunteur laisse un avis.

Projet du module « Fullstack data application » (ESIEE Paris, E5 DSIA, 2026-2027), réalisé seul
avec l'accord de l'enseignant. Le socle a été construit pendant les séances 1 à 6, puis j'y ai
ajouté des fonctionnalités en suivant le flow de la séance 6 : fiche, plan validé,
implémentation avec un agent, pull request, revue, merge.

## Lancer le projet

Prérequis : Docker Desktop démarré, et les ports 8000 et 8080 libres.

```bash
git clone https://github.com/Remy-AbdoulMazidou/gearshare.git
cd gearshare
cp .env.example .env
docker compose up --build
```

Le premier lancement prend une à deux minutes (construction des images). Le service `migrate`
applique les migrations Alembic, puis l'API et le frontend démarrent.

- Site : http://localhost:8080
- API : http://localhost:8000
- Documentation interactive de l'API : http://localhost:8000/docs

La base démarre vide. Pour arrêter : `Ctrl + C`, puis `docker compose down`. Pour repartir d'une
base vide : `docker compose down -v`.

Le `.env.example` contient un `JWT_SECRET` factice, suffisant pour essayer le projet en local.
Pour un vrai déploiement, il faut le remplacer par un secret aléatoire (`openssl rand -hex 32`).

## Ce que fait l'application

- **Sans compte** : parcourir les objets et chercher un mot dans le titre ou la description, sans
  tenir compte des accents (« velo » trouve « Vélo de ville »), avec les filtres « disponibles
  seulement » et tarif maximum, et une pagination.
- **Avec un compte** (http://localhost:8080/inscription) :
  - proposer un objet à prêter
  - demander un prêt sur des dates. Deux prêts acceptés ne peuvent pas se chevaucher, même en
    cas de requêtes simultanées
  - en tant que propriétaire, accepter ou refuser une demande, puis clôturer le prêt
  - en tant qu'emprunteur, retirer sa demande, puis laisser un avis sur un prêt terminé
  - en tant que prêteur, suivre ses statistiques dans un tableau de bord (demandes, taux
    d'acceptation, jours de prêt, revenu).

## Essayer en quelques minutes

1. Dans une fenêtre normale, créez un compte « Alice », connectez-vous, puis « Proposer un objet »
   en cochant « Disponible ».
2. Dans une fenêtre de navigation privée, créez un compte « Bob », cherchez l'objet et demandez un
   prêt sur des dates.
3. Revenez sur Alice : acceptez la demande sur la fiche de l'objet, puis ouvrez le tableau de bord.
4. Avec Bob, redemandez des dates qui chevauchent ce prêt : la demande est refusée.
5. Avec Alice, clôturez le prêt. Bob peut alors laisser un avis, visible sur la fiche de l'objet.

## Fonctionnalités ajoutées au socle

Chaque fonctionnalité a son dossier dans `docs/features/`, avec la fiche, le plan, les prompts
donnés à l'agent et la revue.

| Fonctionnalité | État | Contenu |
|---|---|---|
| 01 · Pas de double réservation | Fait (avant la séance 6, sans fiche ni plan) | Vérification dans le service et contrainte `EXCLUDE` en migration Alembic, course testée entre deux sessions `psql`, `docs/features/01-pas-de-double-reservation/` |
| Avis sur les prêts terminés | Fait (séance 6, PR #4) | Clôture d'un prêt, avis de l'emprunteur, réputation du prêteur, `docs/features/avis/` |
| 02 · Demande de prêt validée par le propriétaire | Fait (PR #5) | Demande en attente, acceptation, refus, retrait, visibilité selon les droits, 7 mutations, `docs/features/demande-pret/` |
| 03 · Tableau de bord du prêteur | Fait (PR #6) | Statistiques par objet et total en une requête d'agrégation, 4 mutations, `docs/features/tableau-de-bord/` |
| Correctif · Suppression d'un objet réservé | Fait (PR #8) | 409 au lieu d'effacer en cascade les réservations et les avis, clé étrangère en `RESTRICT`, `docs/correctifs/suppression-objet.md` |
| 04 · Recherche et filtres des objets | Fait (PR #11) | Recherche sans accents ni casse avec un index trigramme, filtres, total dans `X-Total-Count`, pagination, mesures `EXPLAIN ANALYZE` sur 200 000 objets (`MESURES.md`), `docs/features/recherche/` |

État final : 255 tests, couverture 98 %, lint propre, CI verte, lancement vérifié sur un clone
propre. Bilan du travail avec les agents, avec ses erreurs : `docs/retour-experience.md`.

## Méthode de travail

- **Agents de code.** Séances 1 et 2 : Claude Code. Séance 3 à feature 03 : GitHub Copilot en mode
  Agent. Feature 04 : Claude Code. Les conventions communes à tous les agents sont dans
  `AGENTS.md` (`CLAUDE.md` pointe vers lui).
- **Features.** Fiche écrite avec le skill `fiche-feature` puis validée par moi, plan écrit par
  l'agent planificateur puis validé, une étape et un commit à la fois, revue par l'agent relecteur
  dans une conversation neuve, PR avec revue Copilot et CI, merge. Ma version de VS Code n'affiche
  pas les agents personnalisés : avec Copilot, je les utilise en mode Plan, avec leur fichier comme
  consignes.
- **Prompts** préparés avec Claude (chat), puis donnés à l'agent. Ils sont copiés tels quels dans
  `docs/tp/seance-N/prompts.md` et `docs/features/*/prompts.md`.
- **Reviews.** Chaque étape écrite par l'agent est relue et testée avant le commit, avec l'aide de
  Claude (chat) pour relire les diffs. Le journal (`docs/suivi/journal.md`) sépare ce qui a été
  « Fait par » l'agent, « Fait par Rémy », et « Vérifié » avec les résultats réels.
- **De mon côté** : décisions de conception, réponses aux questions de cadrage, validation des
  fiches et des plans, relecture du code généré, tests manuels avec curl, le navigateur et `psql`,
  tests de mutation, mesures, commits et PR. Les documents mis en forme avec Claude le disent en
  première ligne.

## Lancer les tests

Les tests tournent sur la base PostgreSQL `gearshare_test`, créée automatiquement au premier
démarrage par `db/init/` :

```bash
docker compose run --rm backend pytest
docker compose run --rm backend pytest --cov=app --cov-report=term-missing
```

La CI (`.github/workflows/ci.yml`) vérifie le lint avec Ruff, applique les migrations, lance les
tests sur PostgreSQL et construit les images Docker. Pour lancer Ruff en local sans l'installer :

```bash
docker run --rm -v "$PWD":/src -w /src python:3.12-slim sh -c "pip install -q ruff==0.17.3 && ruff check backend frontend"
```

## Socle construit en séances

| Séance | Livrables |
|---|---|
| 1 · API FastAPI | `backend/`, `docs/tp/seance-1/` (spec, review, prompts, plan de l'agent, review Copilot) |
| 2 · Tests | `backend/tests/` (48 tests, couverture 100 %), `docs/tp/seance-2/` (mutations, prompts) |
| 3 · PostgreSQL | `tp-db/` (schéma, requêtes, `MESURES.md`, schéma v2, `REVIEW-schema.md`, tests de contraintes), `docs/tp/seance-3/` |
| 4 · Webapp | `frontend/`, backend en couches sur PostgreSQL, `backend/alembic/`, `docs/review-migrations.md`, `docs/choix-migrations.md`, `docs/review-couches.md`, `docs/cas-tests-chevauchement.md`, `docs/tp/seance-4/` |
| 5 · Authentification | Inscription, connexion JWT, routes protégées, propriété (403), connexion dans le frontend, `docs/tp/seance-5/` |
| 6 · Feature avec un agent | `AGENTS.md`, skill et agents, `docs/templates/`, feature avis |

Le détail des décisions est dans `docs/suivi/SUIVI.md`, et l'historique des sessions dans
`docs/suivi/journal.md`.

## Organisation du dépôt

| Dossier ou fichier | Contenu |
|---|---|
| `backend/` | API FastAPI en couches (routers, services, repositories, models, schemas), migrations Alembic, tests pytest |
| `frontend/` | Application FastAPI séparée qui sert les pages HTML (Jinja2) et appelle l'API |
| `docker-compose.yml` | Services `db`, `migrate` (migrations Alembic), `backend` et `frontend` |
| `db/init/` | Création de la base de test `gearshare_test` au premier démarrage |
| `db/mesure/` | Feature recherche : base de mesure de 200 000 objets et requêtes du protocole |
| `tp-db/` | TP séance 3 : PostgreSQL, schéma, données, requêtes |
| `docs/` | Fonctionnalités ajoutées, livrables des TP, suivi du projet (index dans `docs/README.md`) |
| `AGENTS.md` | Instructions projet communes à tous les agents |
| `.github/skills/`, `.github/agents/` | Skill `fiche-feature`, agents planificateur et relecteur |

## Stack

FastAPI, Pydantic, pytest, Jinja2, httpx, SQLAlchemy 2.0, Alembic, Docker Compose, PostgreSQL,
PyJWT (HS256), mots de passe hachés en PBKDF2-HMAC-SHA256.

PostgreSQL 16 (`postgres:16`) : c'est la version utilisée dans les TP et les cours du module.
La présentation du module annonce la 17, le choix de garder la 16 est noté dans le suivi.

### Base de données du TP séance 3

```bash
cd tp-db
docker compose up -d
docker compose exec db psql -U gearshare -d gearshare
```

Les scripts de `tp-db/sql/init/` créent le schéma et le jeu de données au premier démarrage.
`docker compose down -v && docker compose up -d` repart d'une base propre.
