# Suivi du projet

Dernière mise à jour : 2026-12-03

## En cours

Séance 5 terminée (100 tests). Fonctionnalité 01 : la contrainte `EXCLUDE` des réservations est
dans une migration Alembic, l'API répond 409 en cas de course. Attaque temporelle sur le login
corrigée. Erreurs 401, 403, 404 et 409 documentées dans OpenAPI, 119 tests verts. CI GitHub Actions
(lint ruff, tests sur PostgreSQL 16, build Docker) sur chaque PR.
Chaque changement passe par une branche et une pull request.
Séance 6 terminée sur la branche `feature/avis` : `AGENTS.md`, skill `fiche-feature`, agents
planificateur et relecteur, feature avis (fiche et plan validés, 6 étapes, revue, 150 tests).
Feature demande de prêt terminée sur la branche `feature/demande-pret` (PR #5) : demande en
attente, acceptation, refus, retrait, visibilité selon les droits, interface, 198 tests, revue.
Feature tableau de bord terminée sur la branche `feature/tableau-de-bord` : statistiques du
prêteur en une requête d'agrégation, total, état vide, page et lien de navigation, 212 tests, revue.

## Prochaine étape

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

- [x] Au moins une fonctionnalité en plus, implémentée avec un agent et documentée (avis, demande de prêt)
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

## Questions ouvertes

- `PATCH /reservations/{id}` n'accepte que `statut: "annulee"` et appelle toujours `cancel`. À
  revoir si une réservation doit un jour passer en `terminee` par l'API.
- Réglé le 2026-12-03 par la feature demande de prêt : un tiers ne voit plus qui emprunte quoi.
- Réglé le 2026-12-03 : la convention des noms de tests contient le nom de la feature
  (`test_stats_ac_...`). Les tests des features avis et demande de prêt gardent l'ancien format.
- Date de rendu : à confirmer (synthèse annoncée par l'enseignant).
