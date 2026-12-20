# Suivi du projet

Dernière mise à jour : 2026-12-20

## État du projet

Projet terminé. Socle des séances 1 à 6 en place (API en couches, PostgreSQL et Alembic, JWT,
frontend, Docker Compose, lint et CI). Quatre fonctionnalités ajoutées (pas de double réservation,
avis, demande de prêt, tableau de bord) et un correctif (suppression d'un objet réservé), chacun
par une branche et une pull request. 216 tests, couverture 98 %, lancement vérifié sur un clone
propre, retour d'expérience écrit.

Feature supplémentaire en cours : recherche et filtres des objets
(`docs/features/recherche/`, branche `feature/recherche`). Fiche et plan (8 étapes) validés le
2026-12-11. Implémentation terminée le 2026-12-19 (étapes 1 à 6, mesures de l'étape 7 par Rémy,
contrôles de l'étape 8), avec deux correctifs (`skip` borné, virgule dans le tarif maximum), puis les correctifs de la
revue et de la revue Copilot le 2026-12-20. 255 tests, couverture 98 %, lint propre, `alembic check` sans différence. Recette manuelle
faite par Rémy, conforme.

## Prochaine étape

Feature recherche : PR #11 ouverte, correctifs de la revue Copilot appliqués le 2026-12-20. À
pousser, attendre la CI verte, puis fusionner.

Envoyer le lien du dépôt à l'enseignant quand la date de rendu est connue. Préparer l'oral :
savoir expliquer chaque choix des trois features.

## Avancement des séances

- [ ] Séance 0 · Docker (optionnelle)
- [x] Séance 1 · API FastAPI : CRUD `items`, `reservations` générée par agent, `REVIEW.md`, review Copilot
- [x] Séance 2 · Tests pytest : 48 tests, notification mockée, mutations (`MUTATIONS.md`)
- [x] Séance 3 · PostgreSQL : schéma, requêtes, transactions, `MESURES.md`, schéma v2 et
  `REVIEW-schema.md` (SQL préparé avec Claude chat, exécuté et vérifié par Rémy)
- [x] Séance 4 · Application en couches, Compose 3 services
  - [x] TP 1 frontend : liste, détail, création, réservation et annulation (PRG, 422, 409)
  - [x] TP 2 backend : couches `items` et `reservations` sur PostgreSQL, Alembic, piège du renommage,
    N+1 (22 → 2 requêtes), service `migrate`, 62 tests sur `gearshare_test`, docs de review
- [x] Séance 5 · Authentification JWT
  - [x] Étape 0 : dépendances, `JWT_SECRET` et `COOKIE_SECURE`
  - [x] Étape 1 : hachage des mots de passe
  - [x] Étape 2 : inscription
  - [x] Étape 3 : connexion et émission d'un JWT
  - [x] Étape 4 : `get_current_user`, `/auth/me` et routes protégées
  - [x] Étape 5 : propriété des items et annulation des réservations en 403
  - [x] Étape 6 : matrice de tests d'authentification
  - [x] Étape 7 : connexion, inscription, déconnexion et transmission du JWT côté frontend
  - [x] Étapes 8 et 9 : failles exploitées (secret faible, expiration, compte supprimé), relecture finale
- [x] Séance 6 · Feature avec un agent : `AGENTS.md`, skill, agents, feature avis de la fiche à la PR

## Rendu final

- [x] Au moins une fonctionnalité en plus, implémentée avec un agent et documentée (avis, demande de prêt, tableau de bord)
- [x] Dossier `docs/` complet (fonctionnalités, traces, choix d'architecture)
- [x] `docs/retour-experience.md` (difficultés, pistes d'amélioration)
- [x] Lancement en une commande vérifié sur un clone propre (2026-12-03)
- [ ] Lien du dépôt envoyé à l'enseignant

## Décisions

- 2026-11-22 : projet en solo, validé par l'enseignant. PostgreSQL 16 conservé, comme dans les
  TP et les cours (la présentation du module cite 17).
- 2026-09-23 à 2026-09-30 : dépôt en `backend/` + `docs/`, frontend ajouté en séance 4,
  commits faits par Rémy. Stockage mémoire et `tp-db/` provisoires jusqu'à PostgreSQL.
- 2026-09-24 à 2026-09-26 : `PUT` réutilise `ItemCreate`, pas de `skip` sur les réservations,
  validation par `loc[-1]`, notification d'annulation tolérante à `ConnectionError` et `TimeoutError`.
- 2026-10-22 : DDL v2 préparé par GitHub Copilot (mode Agent), relu et testé par Rémy.
  `PATCH` d'annulation ajouté au frontend, avec l'ancienne route conservée pour les tests.
- 2026-10-27 : Alembic lit la configuration, les repositories ne font pas de `commit`, et
  les tests utilisent `gearshare_test` avec une transaction annulée par test.
- 2026-10-27 : `OwnerRead` et `selectinload(Item.owner)` font passer `GET /items` de 22 à 2 requêtes.
- 2026-10-30 : migrations via un service Compose `migrate`. Inscription et connexion JWT en couches.
- 2026-10-30 : `get_current_user` utilise `OAuth2PasswordBearer`, relit l'utilisateur par
  `UserRepository` et uniformise les erreurs d'authentification en 401 avec `Bearer`.
- 2026-10-30 : `owner_id` et `borrower_id` viennent du jeton. `ItemService` vérifie la propriété
  avant PUT, PATCH et DELETE. `ReservationService` autorise l'annulation à l'emprunteur ou au
  propriétaire de l'item, dans l'ordre 404, 403, 409.
- 2026-10-30 : les fixtures `client_alice` et `client_bob` utilisent des instances distinctes
  de `TestClient`. La matrice couvre les accès anonymes, propriétaires et autres utilisateurs.
- 2026-10-30 : le frontend lit le JWT dans le cookie `access_token`, le transmet en paramètre à
  `ApiClient`, et redirige les `401` vers `/connexion` sans stocker le jeton dans le client partagé.
- 2026-10-30 : contrainte `EXCLUDE` des réservations ajoutée par une migration écrite à la main
  (autogenerate ne la détecte pas). Le service garde sa vérification, la base est le dernier
  garde-fou et l'API répond 409 en cas de course (`docs/features/01-pas-de-double-reservation/`).
- 2026-12-03 : une demande de prêt est une réservation au statut `en_attente`. Une seconde
  contrainte `EXCLUDE` interdit deux demandes en attente qui se chevauchent pour le même
  emprunteur et le même objet. Réservations actives visibles par tous, demandes visibles par
  l'emprunteur et le propriétaire seulement, nom de l'emprunteur réservé au propriétaire, filtre
  dans la requête SQL (`docs/features/demande-pret/`).
- 2026-12-03 : tableau de bord du prêteur calculé en une requête (LEFT JOIN, comptages
  conditionnels, GROUP BY objet), revenu en Decimal renvoyé en chaîne JSON, taux arrondi avec
  ROUND_HALF_UP, identité tirée du jeton sans aucun identifiant de prêteur dans la requête
  (`docs/features/tableau-de-bord/`).
- 2026-12-11 : fiche de la feature recherche validée. Recherche dans le titre et la description
  sans tenir compte des accents ni de la casse (unaccent, un index GIN trigramme d'expression),
  % et _ cherchés tels quels, filtres disponibilité et tarif maximum inclusif, tri par id
  décroissant. `GET /items` garde sa liste, `skip` et `limit`. Le total passe dans l'en-tête
  `X-Total-Count` (requête COUNT séparée), et le numéro de page est validé par le frontend.
  Extensions et index créés aussi dans `conftest.py`, avec un test EXPLAIN qui vérifie l'usage de
  l'index (`docs/features/recherche/`).
- 2026-12-11 : plan de la feature recherche. L'index est déclaré dans le modèle `Item` et écrit
  à la main dans la migration, comme la contrainte `EXCLUDE` : `conftest.py` ne crée que les
  extensions et la fonction. Le tri par id décroissant change l'ordre de `GET /items`, et les
  deux tests existants qui supposaient l'ordre croissant sont adaptés. Mesures sur une base
  séparée `gearshare_mesure`, remplie par un script SQL versionné (`db/mesure/`), lancées par Rémy
  avec la médiane de 5 exécutions.
- 2026-12-11 : `alembic check` signalait une fausse différence sur l'expression de l'index
  (parenthèses ajoutées par PostgreSQL). L'index `items_recherche_trgm_idx`, et lui seul, est
  exclu de la comparaison par un `include_object` dans `backend/alembic/env.py`.
- 2026-12-19 : `skip` et `limit` gardent les messages de Pydantic, en anglais : le frontend les
  calcule, l'utilisateur ne les voit pas. Les messages de `q`, de `tarif_max` et de la page sont
  en français.
- 2026-12-19 : `skip` borné à `SKIP_MAX = 2**63 - 1` (OFFSET bigint de PostgreSQL), 422 au-delà
  au lieu d'une 500. Le frontend plafonne le `skip` calculé à la même valeur. Défaut antérieur à
  la feature, trouvé par Claude Code à l'étape 5.
- 2026-12-19 : le frontend accepte la virgule décimale dans le tarif maximum (remplacée par un
  point avant l'appel à l'API, saisie réaffichée telle quelle).
- 2026-12-19 : mesures sur 200 000 objets (`docs/features/recherche/MESURES.md`). Terme rare :
  page et total environ 2 400 et 2 900 fois plus rapides avec l'index. Terme fréquent : aucun
  gain, la page passe par la clé primaire et le total reste vers 88 ms.
- 2026-12-20 : correctifs de la revue de la feature recherche. `q` contenant un caractère NUL :
  422 avec un message en français au lieu d'une 500. `tarif_max` ramené à `TARIF_JOUR_MAX`
  (999999.99, maximum de `Numeric(8, 2)`), `tarif_max=1e200000` donne 200 au lieu d'une 500.
  Puis arrondi au centime inférieur, pour `tarif_max=1e-200000` (défaut trouvé par Rémy).
  Numéro de page du frontend limité aux chiffres ASCII (2_0, +2 et chiffres pleine chasse
  refusés). Plan complété (downgrade des extensions, `backend/alembic/env.py`).
- 2026-12-20 : correctifs de la revue Copilot de la PR #11. `items_recherche_trgm_idx` n'est
  plus exclu d'`alembic check` que s'il existe dans le modèle et dans la base : un index
  manquant ou en trop est de nouveau signalé. Numéro de page du frontend limité à 100 chiffres
  (« Le numéro de page est trop grand. », 422), `int()` refusant au-delà de 4 300 chiffres.

## Questions ouvertes

- `PATCH /reservations/{id}` n'accepte que `statut: "annulee"` et appelle toujours `cancel`. À
  revoir si une réservation doit un jour passer en `terminee` par l'API.
- Réglé le 2026-12-03 par la feature demande de prêt : un tiers ne voit plus qui emprunte quoi.
- Réglé le 2026-12-03 : la convention des noms de tests contient le nom de la feature
  (`test_stats_ac_...`). Les tests des features avis et demande de prêt gardent l'ancien format.
- Réglé le 2026-12-03 (PR #8) : supprimer un objet effaçait en cascade ses réservations et ses
  avis. Refus en 409, clé étrangère en `RESTRICT` (`docs/correctifs/suppression-objet.md`).
- Limite connue de la feature recherche : sur un terme présent presque partout, le total
  (`COUNT(*)`) relit presque toute la table, environ 90 ms pour 200 000 objets. Invisible à
  l'échelle de GearShare. Sur un catalogue bien plus grand, il faudrait un total approximatif ou
  plafonné.
- Date de rendu : à confirmer (synthèse annoncée par l'enseignant).
