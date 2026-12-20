# Journal des sessions

Une entrée par session de travail, la plus récente en bas.

## 2026-09-23 · Initialisation

- Fait par : Rémy
- Création du dépôt à partir du `projet-demo` de la séance 1.
- Mise en place de `CLAUDE.md`, du suivi (`docs/suivi/`) et des commandes `/reprendre` et `/cloturer`.

## 2026-09-24 · TP séance 1, étapes 1 à 4

- Fait par : Claude Code pour le code, Rémy pour les tests et les commits.
- Étape 1 : route `GET /items/{item_id}` avec `Path(ge=1)`.
- Étape 2 : route `GET /items` avec `skip`, `limit` (plafonné à 100), `q` et `disponible`.
- Étape 3 : `app/schemas/item.py` (`ItemCreate`, `ItemRead`) avec `extra="forbid"`,
  stockage `FAKE_DB` en mémoire et `POST /items` en 201.
- Étape 4 : `ItemUpdate`, filtres et pagination réels sur `GET /items`, `GET`/`PUT`/`PATCH`
  unitaires avec 404, `DELETE` en 204 sans corps.
- Quatre commits, un par étape. Étapes 5 et 6 volontairement non faites.
- Problème rencontré : le TP laisse entendre que `disponible=oui` est accepté comme booléen.
  En réalité Pydantic v2 n'accepte que les valeurs anglaises (`true`, `yes`, `on`, `1`,
  `false`, `no`, `off`, `0`) ; `oui` renvoie donc 422, comme `peut-etre`.
- Vérification faite par Rémy : `exclude_unset=True` retiré du `PATCH` pour observer le bug,
  la `description` était bien écrasée à `null`, puis remis en place.
- Corrections de Rémy : aucune sur le code, l'arbre de travail committé est identique à ce qui
  a été produit. Seul le message du commit de l'étape 1 a été reformulé.

## 2026-09-24 · TP séance 1, étapes 5 et 6

- Fait par : Rémy pour les tests, les décisions et les commits ; Claude Code pour le code.
  Review : vérifications, tests et décisions faits par Rémy, texte mis en forme avec l'aide
  de Claude.
- Étape 5 : routes `items` déplacées dans `app/routers/items.py` derrière un
  `APIRouter(prefix="/items", tags=["items"])`, avec `FAKE_DB` et `_next_id`. `main.py` réduit
  à la création de l'app, `include_router` et `/health`. Refactoring vérifié en comparant
  `/openapi.json` avant et après : chemins, paramètres et codes identiques, seuls les `tags`
  changent.
- Étape 6 : `docs/tp/seance-1/SPEC-reservations.md` reprend le modèle donné dans le TP, relue
  et validée par Rémy ; puis ressource `reservations` générée par Claude Code en mode Plan
  (schéma, router, branchement).
  Validation croisée des dates par `model_validator(mode="after")`, 409 sur double annulation.
- Traces du TP : `plan-agent.md`, `prompts.md` et `REVIEW.md` dans `docs/tp/seance-1/`.
- L'agent a posé deux questions avant de coder (`ReservationUpdate`, `skip`) plutôt que de
  trancher seul. Réponses de Rémy : ne pas créer le schéma, ne pas ajouter `skip`.
- Points relevés, non corrigés car hors spec : 404 et 409 n'apparaissent pas dans `/docs`
  faute de `responses=` sur les routes ; l'erreur de dates renvoie `loc: ["body"]` sans nom de
  champ, à prendre en compte pour les tests de la séance 2.
- Corrections de Rémy : aucune sur le code, d'après `REVIEW.md`. Le `ge=1` ajouté par l'agent sur
  le filtre `item_id` de la liste a été gardé, bien que la spec ne le demandait pas.
- Correction faite pendant la clôture : la ligne « Décisions » du 2026-09-24 disait que
  `FAKE_DB` était dans `main.py`, ce qui n'est plus vrai depuis l'étape 5.

## 2026-09-26 · TP séance 2, étape 1

- Fait par : Claude Code pour le code, Rémy pour la validation du plan et les décisions.
- `pytest==8.3.3`, `pytest-cov==5.0.0` et `httpx==0.27.2` ajoutés à `requirements.txt`, avec les
  mêmes versions que le projet-demo.
- `pytest.ini`, `tests/__init__.py` et `tests/test_health.py` copiés du projet-demo.
- `Dockerfile` : `COPY tests` et `COPY pytest.ini`. `docker-compose.yml` : volumes sur `tests/`
  et `pytest.ini`, pour que les tests soient pris en compte sans refaire le build.
  Le Dockerfile du demo ne copie pas `tests/`, d'où l'adaptation.
- `_next_id` global remplacé par une fonction `_next_id()` dans les deux routers.
- Vérifié : `docker compose run --rm api pytest` donne 1 test vert ; API démarrée, ids 1, 2, 3,
  suppression du 3, le `POST` suivant redonne 3.
- Problème relevé, non corrigé : avertissement de dépréciation `anyio.abc.BlockingPortal`, qui
  vient de `starlette`, car `anyio` n'est pas épinglé. Sans effet sur les tests.
- Prompt copié dans `docs/tp/seance-2/prompts.md`.

## 2026-09-26 · TP séance 2, étape 2

- Fait par : Claude Code pour le code, Rémy pour la validation du plan et des deux choix.
- `tests/conftest.py` : dataclass `Storage` avec `reset_all()`, fixtures `storage`, `client`
  (qui dépend de `storage`) et `item_velo`, sans `autouse`, comme dans les sections 3.4 et 3.5.
- `test_health.py` passe par la fixture `client`.
- `tests/test_items.py` : 29 tests (dont 13 cas en `parametrize`). Cas nominaux, 422 avec
  `loc[-1]` sur création, `PATCH`, query et path, un 404 par `raise` du router, `PATCH` partiel,
  `DELETE` puis `GET`, filtres `q` et `disponible`, pagination préparée par `storage`.
- Vérifié : 30 tests verts ; un test seul passe aussi avec `-k` ; couverture totale 81 %,
  `routers/items.py` à 100 %, `routers/reservations.py` à 39 % (pas encore testé).

- Contrôle : retrait de `exclude_unset=True` sur une copie dans le conteneur, le test
  `test_patch_partiel_conserve_les_autres_champs` passe au rouge comme attendu.
- Prompt copié dans `docs/tp/seance-2/prompts.md` (Prompt 2).

## 2026-09-26 · TP séance 2, étape 3

- Fait par : Claude Code pour le code, Rémy pour la validation du plan.
- `conftest.py` : fixture `reservation_active`, qui dépend de `item_velo`.
- `tests/test_reservations.py` : 12 tests (création 201, lecture, dates inversées et égales en
  422, `item_id` à 0 et `statut` envoyé en 422, `limit=101` en 422, filtre `item_id`, 404 sur
  `GET` et sur `annuler`, annulation 200, seconde annulation 409 avec statut resté `annulee`).
- `tests/test_schemas.py` : 3 tests unitaires sans HTTP.
- Erreur de dates : `loc` vaut `["body"]` sans nom de champ. Assertion retenue :
  `loc == ["body"]` et `"date_fin" in msg` (mot de notre message, pas le préfixe Pydantic).
- Vérifié : 45 tests verts, couverture 100 %. Mutations sur une copie dans le conteneur :
  `<=` remplacé par `<` fait échouer le cas des dates égales ; sans la branche 409, le test
  de double annulation échoue.
- Problème relevé, non corrigé : `POST /reservations` avec un `item_id` inexistant renvoie 201.
  La spec ne l'interdit pas. Noté dans les questions ouvertes.
- Prompt copié dans `docs/tp/seance-2/prompts.md` (Prompt 3).

## 2026-09-26 · TP séance 2, étape 4

- Fait par : Claude Code pour le code, Rémy pour la décision et la correction du plan.
- `routers/reservations.py` : fonction `envoyer_notification_annulation(reservation_id)` qui
  simule l'envoi par un log, appelée par mot-clé après le passage à `annulee`.
- Décision de Rémy : l'annulation reste acquise si la notification échoue (200).
- Correction de Rémy sur le plan : le plan n'attrapait que `ConnectionError`. Rémy a demandé
  `(ConnectionError, TimeoutError)`, pour qu'un délai dépassé ne donne pas un 500, et un
  `parametrize` sur les deux exceptions.
- `test_reservations.py` : `test_annulation_envoie_une_notification` (`assert_called_once_with`)
  et `test_annulation_reussit_meme_si_la_notification_echoue` en `parametrize`
  (`connexion`, `delai`), avec `monkeypatch.setattr` et `Mock(side_effect=...)`.
- Vérifié : 48 tests verts, couverture 100 %. Mutation sur une copie : sans `TimeoutError`
  dans le `except`, le cas `delai` échoue.
- Prompt copié dans `docs/tp/seance-2/prompts.md` (Prompt 4).

## 2026-09-26 · Clôture de la session (TP séance 2)

- Fait par : Claude Code pour le code et les traces des étapes 1 à 4 ; Rémy pour la
  validation des plans, les décisions, les tests de mutation (lancés et observés par lui)
  et les six commits. `MUTATIONS.md` et la dernière section de `docs/tp/seance-1/REVIEW.md`
  ont été mis en forme avec l'aide de Claude (chat) à partir des résultats de Rémy, comme
  indiqué en tête de ces fichiers.
- Bilan : TP séance 2 terminé. 48 tests verts (`test_health`, `test_items`,
  `test_reservations`, `test_schemas`), couverture 100 %. Prompts 1 à 4 dans
  `docs/tp/seance-2/prompts.md`.
- Mutations lancées et observées par Rémy (`MUTATIONS.md`) : double annulation, dates égales,
  `extra="forbid"`, plafond de pagination. Les quatre sont détectées. Constat : seul le cas
  des dates égales détecte `<=` remplacé par `<`.
- Problèmes rencontrés : avertissement de dépréciation `anyio` (non épinglé), sans effet ;
  une commande de vérification mal écrite par l'agent à l'étape 1 (variable zsh non découpée),
  relancée aussitôt ; `tp/README.md` de la séance 2 incomplet côté enseignant.
- Corrections de Rémy : au plan de l'étape 4, ajout de `TimeoutError` dans le `except` et d'un
  `parametrize` sur les deux exceptions. Aucune modification du code produit constatée dans les
  commits. Trois messages de commit reformulés (étapes 2, 3 et 4).
- Clôture : `SUIVI.md` raccourci (décisions de la séance 2 regroupées).

## 2026-09-30 · TP séance 3, étapes 0 à 4

- Fait par : Rémy pour tout le contenu de `tp-db/`. SQL préparé avec l'aide de Claude (chat),
  exécuté et vérifié par Rémy dans `psql`. Claude Code : reprise de session, `git pull` du
  support de cours, lecture du cours et du TP, puis ce suivi. Claude Code n'a créé ni modifié
  aucun fichier de `tp-db/`.
- Support : séance 3 publiée par l'enseignant (commit `29870a2`), récupérée dans `../cours/`.
  Le `tp/README.md` de la séance 2 n'a pas été complété.
- Étapes 0 et 1 : `docker-compose.yml` PostgreSQL 16 (volume nommé, init, healthcheck),
  `sql/init/01-schema.sql` (`users`, `items`, `reservations`).
- Étape 2 : `sql/init/02-seed.sql`. Les 5 insertions qui doivent échouer échouent, avec les
  contraintes `users_email_key`, `items_owner_id_fkey`, `items_tarif_jour_check`,
  `dates_coherentes` et `statut_valide`. Suppression de Bob testée avec et sans cascade.
- Étape 3 : les 8 requêtes dans `sql/requetes.sql`, avec leurs résultats.
- Étape 4 : transactions, isolation et atomicité.
- Décision de Rémy : un compte supprimé sera désactivé et anonymisé plutôt qu'effacé, pour
  garder l'historique des autres utilisateurs.
- Problèmes rencontrés : `requetes.sql` abîmé lors d'un collage, corrigé par Rémy dans un
  commit séparé (`64e8bf0`). Claude Code avait d'abord proposé un plan où il écrivait le
  `docker-compose.yml` et des trames de fichiers.
- Corrections de Rémy : plan de l'agent refusé. Règle posée pour la séance 3 : aucun fichier
  SQL ni compose de `tp-db/` créé ou modifié par l'agent, rôle limité au suivi sur demande.
- Non vérifié par Claude Code : le SQL n'a été ni relu ni exécuté par l'agent. Les résultats
  des étapes 2 et 4 sont rapportés par Rémy.
- Reste : étape 5 (index, `MESURES.md`) et étape 6 (schéma v2, `REVIEW-schema.md`).

## 2026-10-06 · Seconde review de reservations, dépôt public

- Fait par : Rémy. Claude Code : mise à jour du suivi seulement.
- Seconde review de `reservations` faite par Rémy avec GitHub Copilot Chat, même grille que la
  première. Réponse complète dans `docs/tp/seance-1/review-copilot.md`, comparaison des deux
  reviews dans `REVIEW.md` (commit `429ba3f`).
- Les commits de la séance 3 sont poussés : `main` à jour avec `origin/main`, vérifié par
  Claude Code après `git fetch`.
- Dépôt rendu public par Rémy. Non vérifié par Claude Code (`gh` non installé).
- Problèmes rencontrés : aucun.
- Reste : étapes 5 et 6 du TP séance 3.

## 2026-10-22 · TP séance 3, étapes 5 et 6

- Fait par : Rémy pour les mesures dans `psql`, les tests et la correction du trigger. GitHub
  Copilot (mode Agent) pour le DDL du schéma v2. Review et mise en forme de `MESURES.md` et
  `REVIEW-schema.md` avec l'aide de Claude (chat).
- Étape 5 : index sur `titre`, `LIKE '%...'`, index sur `disponible`, question bonus sur la
  collation `en_US.utf8` et `varchar_pattern_ops`. Résultats dans `tp-db/MESURES.md`.
- Étape 6 : `03-schema-v2.sql` (avis, tags, `item_tags`, contrainte `EXCLUDE`, trigger), review
  avec la grille du prof, 7 insertions qui échouent dans `tests-contraintes.sql`.
- Problèmes rencontrés : condition du trigger inversée après ma première correction
  (`NOT EXISTS` gardé). Trouvé grâce aux tests, corrigé, base reconstruite avec `down -v`.
- Vérifié : `docker compose down -v && docker compose up -d` reconstruit la base avec 01, 02 et 03.

## 2026-10-22 · TP séance 4, étapes 0 et 1

- Fait par : Rémy pour l'étape 0, avec l'aide de Claude (chat). GitHub Copilot (mode Agent)
  pour le squelette du frontend, plan validé par Rémy. Prompt dans `docs/tp/seance-4/prompts.md`.
- Étape 0 : `docker-compose.yml` déplacé à la racine avec `git mv`, service `api` renommé
  `backend`, README et `CLAUDE.md` mis à jour.
- Étape 1 : frontend FastAPI (dépendances, Dockerfile, Jinja2, `/static`, redirection de `/`
  vers `/items`, templates de base et d'erreur, CSS du cours), service `frontend` dans Compose.
- Vérifié : 48 tests verts après le déplacement. Deux services `Up`, `/` répond 307 vers
  `/items`, CSS en 200.
- Reste : étapes 2 à 6 du TP frontend.

## 2026-10-22 · TP séance 4, étape 2

- Fait par : Rémy pour l'observation des erreurs dans `/docs` et l'expérience `localhost`.
  GitHub Copilot (mode Agent) pour le code, plan validé par Rémy.
- `frontend/app/api_client.py` : `ApiClient` avec `list_items`, `get_item` et `create_item`,
  erreurs HTTP et réseau traduites en `ApiError`, instance unique configurée par `API_BASE_URL`.
- `ApiError.messages()` : un `detail` en chaîne (404) ou en liste d'erreurs (422) devient une
  liste de messages affichables.
- `frontend/app/main.py` : gestionnaire global d'`ApiError` qui rend `erreur.html`.
- Vérifié : `messages()` testé dans le conteneur frontend. `list_items()` depuis le conteneur
  renvoie les objets créés dans `/docs`. Avec `http://localhost:8000`, `ApiError 503`, car
  `localhost` désigne le conteneur frontend lui-même. Remis à `http://backend:8000`.

## 2026-10-22 · TP séance 4, étape 3

- Fait par : GitHub Copilot (mode Agent), plan validé par Rémy.
- `frontend/app/routers/items.py` : routes `GET /items` et `GET /items/{item_id}` qui passent
  uniquement par `api_client`, puis rendent les templates correspondants.
- `frontend/app/main.py` : router des pages d'objets inclus.
- `frontend/app/templates/items/list.html` : tableau des objets et lien « Proposer un objet ».
  `detail.html` affiche le titre, la description, le tarif, le statut et le retour à la liste.
- Vérifié : Compose démarre ; `/` répond 307 vers `/items`, la liste et le détail répondent 200,
  un objet inexistant répond 404 avec la page d'erreur, l'échappement de `<b>Test XSS</b>` est
  actif, `git diff --check` réussit et les 48 tests backend passent.
- Vérifié par Rémy dans le navigateur : 404 visible dans l'onglet Network sur `/items/9999`,
  titre `<b>Test XSS</b>` affiché en texte dans la liste.

## 2026-10-22 · TP séance 4, étape 4

- Fait par : GitHub Copilot (mode Agent), plan validé par Rémy.
- `frontend/app/routers/items.py` : `GET /items/new` affiche le formulaire ; `POST /items`
  lit les champs avec `Form()`, transmet la description vide comme `None`, utilise `False`
  quand la case « disponible » est décochée et redirige en 303 vers le détail après création.
- En cas d'`ApiError 422`, le formulaire est rendu avec le code 422, les messages de
  `exc.messages()` et les valeurs saisies ; les autres erreurs remontent au gestionnaire global.
- `frontend/app/templates/items/form.html` : champs HTML contraints et préremplis, sans
  JavaScript ni filtre `safe`.
- Vérifié : `docker compose up -d --build backend frontend` réussit ; `GET /items/new` répond
  200 ; une création valide répond 303 vers le détail ; une saisie invalide répond 422 avec
  le message du backend et les champs préremplis. Syntaxe Python et diagnostics Pylance sans
  erreur.

## 2026-10-22 · TP séance 4, étape 5

- Fait par : GitHub Copilot (mode Agent).
- Ajout de `ReservationUpdate` et de `PATCH /reservations/{reservation_id}` pour annuler une
  réservation depuis le frontend.
- Logique d'annulation factorisée entre PATCH et POST, avec conservation des réponses 404 et 409
  et de la notification.
- Ajout de quatre tests PATCH : succès, réservation inexistante, réservation déjà annulée et
  statut invalide.
- Le filtre `item_id` de `GET /reservations` était déjà présent.

## 2026-10-22 · TP séance 4, étape 5 frontend

- Fait par : GitHub Copilot (mode Agent), plan validé par Rémy.
- `frontend/app/api_client.py` : ajout des appels de liste, création et mise à jour du statut
  des réservations.
- `frontend/app/routers/reservations.py` : ajout des routes frontend de réservation et
  d'annulation, avec redirections PRG et réaffichage des erreurs 409/422.
- `frontend/app/routers/items.py` et `detail.html` : chargement et affichage des réservations,
  formulaire de réservation et boutons d'annulation.
- Vérifié : syntaxe Python, diagnostics Pylance, `git diff --check`, construction Compose,
  démarrage des deux services, redirections 303, erreur 422 avec message backend, et second
  appel d'annulation redirigé vers `annulation=deja`.
- Fait par Rémy : correction de `ApiError.messages()`. Une erreur du `model_validator` a
  `loc = ["body"]` et Pydantic préfixe le message par « Value error, ». Le message affiché
  devient « date_fin doit être postérieure à date_debut ».
- Vérifié par Rémy dans le navigateur : réservation valide avec message de confirmation et une
  seule réservation après rechargement, dates à l'envers avec message lisible et dates
  conservées, annulation, puis double annulation via le bouton Précédent qui affiche
  « Cette réservation est déjà annulée. ».

## 2026-10-22 · TP séance 4, étape 6

- Fait par : Rémy.
- Backend arrêté avec `docker compose stop backend` : la liste affiche la page « Le service est
  momentanément indisponible », avec un statut 503 visible dans l'onglet Network, sans stack trace.
- Backend relancé avec `docker compose start backend` : la liste est vide. Le stockage du backend
  est en mémoire et a été vidé au redémarrage. Le frontend ne stocke rien, il n'a rien perdu.
- TP 1 de la séance 4 terminé. Reste : TP 2, brancher le backend sur PostgreSQL sans modifier le
  frontend.

## 2026-10-27 · TP séance 4, étape 1 backend

- Fait par : GitHub Copilot (mode Agent).
- Création de `Settings` avec `database_url` obligatoire et `sql_echo` désactivé par défaut.
- Création de l'engine SQLAlchemy, de `SessionLocal`, de `get_db` et de l'alias `DbSession`.
- Ajout de `.env.example` avec les variables PostgreSQL et `DATABASE_URL` utilisant l'hôte Docker
  `db`.
- Vérifié : syntaxe Python valide, import de la configuration dans une image reconstruite et
  52 tests backend verts.

## 2026-10-27 · TP séance 4, étape 2

- Fait par : GitHub Copilot (mode Agent).
- Création de la base déclarative et des modèles SQLAlchemy `User`, `Item` et `Reservation`
  à partir de `tp-db/sql/init/01-schema.sql`.
- Ajout des clés étrangères indexées, des contraintes `CHECK` nommées, des valeurs par défaut
  côté serveur et des relations bidirectionnelles.
- Import des modèles dans `app/models/__init__.py`.
- Prompt ajouté dans `docs/tp/seance-4/prompts.md`.
- Vérifié : validation ciblée des métadonnées et 52 tests backend verts.

## 2026-10-27 · TP séance 4, étape 3

- Fait par : GitHub Copilot (mode Agent).
- Branchement d'Alembic sur `settings.database_url` et `Base.metadata`, avec import des trois
  modules de modèles.
- Ajout du service PostgreSQL avec volume nommé et healthcheck, et attente de sa disponibilité
  par le backend dans Compose.
- Copie et montage d'Alembic dans l'image et le conteneur backend.
- Aucune migration générée ni appliquée. Aucune modification du frontend, des routers ou de
  `main.py`.

## 2026-10-27 · TP séance 4, étape 4

- Fait par : GitHub Copilot (mode Agent).
- Création des exceptions métier, des schémas Pydantic avec `owner_id`, du repository et du
  service `items`.
- Remplacement de `FAKE_DB` par la chaîne `DbSession`, `ItemRepository` et `ItemService` dans le
  router, en conservant les routes et les statuts de la séance 1.
- Ajout de la traduction globale des exceptions métier en réponses HTTP dans `main.py`.
- Prompt ajouté dans `docs/tp/seance-4/prompts.md`.
- Vérifié : chaque fichier relu après modification, syntaxe Python du backend valide et `git diff
  --check` sans erreur.

## 2026-10-27 · TP séance 4, étape 4 · point de contrôle

- Fait par : GitHub Copilot (mode Agent).
- Ajout de `UserRepository` et vérification de l'existence du propriétaire dans `ItemService`
  avant création, remplacement et modification de `owner_id`.
- Un propriétaire inexistant déclenche maintenant `RessourceIntrouvable` avec un message clair,
  traduit en 404 par le gestionnaire global, avant toute écriture.
- Prompt ajouté dans `docs/tp/seance-4/prompts.md`.
- Vérifié par Rémy avec `curl` et `psql` : création d'un item, liste, 404 sur `/items/9999`,
  ligne présente dans la table `items`, données conservées après `docker compose restart`.
- Point de contrôle de l'étape 1, testé par Rémy : `POST /items` avec `owner_id: 999` donnait
  500 et rien n'était écrit en base (`rollback` de `get_db`). Correction demandée à Copilot : le
  service vérifie le propriétaire, réponse 404 « Utilisateur 999 introuvable ».

## 2026-10-27 · TP séance 4, tests PostgreSQL

- Fait par : GitHub Copilot (mode Agent).
- `Settings` accepte `test_database_url` et `.env.example` documente `TEST_DATABASE_URL` vers
  `gearshare_test`.
- `backend/tests/conftest.py` utilise un engine de session avec `create_all`/`drop_all`, une
  session par test dans une transaction annulée, un override de `get_db`, une fixture `alice`
  insérée par `flush()` et une fixture `item_velo` créée avec `owner_id=alice.id`.
- Les tests d'items modifiés sont :
  - `test_creer_item_renvoie_201_avec_un_id` : ajout de `owner_id` obligatoire dans la requête.
  - `test_remplacer_item_remplace_tous_les_champs` et
    `test_remplacer_item_inexistant_renvoie_404` : ajout de `owner_id` obligatoire dans les
    payloads `PUT`.
  - `test_creer_item_invalide_renvoie_422` : ajout de `owner_id` aux payloads pour conserver
    les mêmes vérifications de validation.
  - `test_filtre_q_ignore_la_casse`, `test_filtre_disponible_ne_garde_que_les_items_correspondants`,
    `test_lister_avec_skip_et_limit_renvoie_la_bonne_tranche` et
    `test_lister_sans_limit_renvoie_20_items_au_plus` : remplacement de l'écriture directe dans
    `FAKE_DB` par des items SQLAlchemy liés à `alice`, sans changer les assertions.
  - `test_filtre_item_id_ne_garde_que_les_reservations_de_cet_item` : ajout de `owner_id` à la
    création du second item.
  - `test_creer_item_avec_owner_id_inexistant_renvoie_404` : nouveau cas vérifiant le message
    `Utilisateur 999 introuvable`.
- Le repository flush désormais une suppression, et la liste des items est ordonnée par id pour
  préserver le comportement observé par les tests.
- Vérifié : `docker compose run --rm -e TEST_DATABASE_URL=... backend pytest` : 53 tests verts.
- Vérifié par Rémy : base gearshare_test créée avec createdb, TEST_DATABASE_URL ajouté à mon .env, puis `docker compose run --rm backend pytest` donne 53 tests verts.

## 2026-10-27 · TP séance 4, étape 5 · propriétaire dans les items

- Fait par : GitHub Copilot (mode Agent).
- Ajout de `OwnerRead`, limité à `id` et `display_name`, puis ajout du champ `owner` à `ItemRead`.
- La relation SQLAlchemy `Item.owner` est utilisée par Pydantic grâce à `from_attributes=True`.
- La requête de liste de `ItemRepository` n'a pas été modifiée : la mesure du N+1 est réservée à la suite de l'étape.
- Prompt ajouté dans `docs/tp/seance-4/prompts.md`.
- Vérifié : `docker compose run --rm backend pytest` donne 53 tests verts.
- Fait par Rémy : mesure du N+1 avec SQL_ECHO=true (22 requêtes SELECT pour une page de 23 items, 20 propriétaires différents insérés avec generate_series), correction avec selectinload(Item.owner) dans ItemRepository.list, puis 2 requêtes. SQL_ECHO remis à false.
- Relecture du dépôt par Rémy avec l'aide de Claude : URL de test masquée dans .env.example, blocs de code non fermés dans prompts.md, code inutile retiré (alias, imports), SUIVI, README et backend/README.md mis à jour.

## 2026-10-30 · TP séance 4, étapes 6.1 et 6.2

- Fait par : GitHub Copilot (mode Agent).
- Ajout du service Compose `migrate`, construit depuis `backend`, qui applique `alembic upgrade head`
  après la disponibilité de PostgreSQL ; le backend attend sa réussite.
- Ajout du script d'initialisation PostgreSQL qui crée `gearshare_test` au premier démarrage du volume.
- Prompt ajouté dans `docs/tp/seance-4/prompts.md`.
- Vérifié : `docker compose config`.
- Fait par Rémy : vérification depuis zéro (down -v puis un seul up : migrate en Exited (0), backend démarré après, gearshare_test créée), puis expériences pour docs/choix-migrations.md : second up sans nouvelle migration, migration cassée volontairement (migrate en Exited (1), backend jamais démarré, base intacte), --reload toujours actif et docker compose run --rm migrate.
- Fait par Rémy : étape 6.4. Erreur « owner_id : Field required » observée dans le frontend, utilisateur de démo inséré, owner_id fixé à 1 dans frontend/app/routers/items.py avec un TODO séance 5, deux objets créés depuis le frontend et toujours présents après docker compose restart.

## 2026-10-30 · TP séance 4, étape 7

- Fait par : GitHub Copilot (mode Agent).
- Création de `ReservationRepository` (`get`, `list` avec filtre et pagination, `add`,
  `has_active_overlap`) et de `ReservationService` pour centraliser les règles métier :
  item ou emprunteur inexistant, item indisponible, chevauchement actif et annulation non
  active.
- `ReservationCreate` reçoit `borrower_id` et `ReservationRead` est construit depuis
  l'objet SQLAlchemy. Le router utilise les dépendances de base de données, conserve les
  quatre routes attendues et la route historique d'annulation, sans `FAKE_DB`.
- Le modèle n'ayant pas changé et la migration initiale contenant déjà `borrower_id`, aucune
  migration n'a été créée.
- `tests/conftest.py` : suppression de `Storage`, ajout de la fixture `borrower`, et création
  des réservations de test avec `borrower_id`.
- Tests modifiés et raisons :
  - `test_creer_reservation_renvoie_201_avec_statut_active` : ajout de l'emprunteur requis et
    vérification de `borrower_id`.
  - `test_creer_reservation_avec_dates_invalides_renvoie_422` : ajout de l'emprunteur requis
    sans changer l'assertion de validation des dates.
  - `test_creer_reservation_avec_champ_invalide_renvoie_422` : ajout de `borrower_id` pour
    conserver les cas de validation ciblés.
  - `test_filtre_item_id_ne_garde_que_les_reservations_de_cet_item` : ajout de
    la fixture `borrower` et de `borrower_id` à la seconde réservation.
  - `test_annulation_envoie_une_notification` et
    `test_annulation_reussit_meme_si_la_notification_echoue` : déplacement du monkeypatch
    vers le service, où se trouve désormais la notification.
  - `test_reservation_valide_est_acceptee` et `test_dates_inversees_sont_refusees_par_le_schema` :
    ajout de `borrower_id` au contrat du schéma.
- Ajout de `test_service_refuse_les_chevauchements_et_accepte_les_autres`, paramétré sur avant,
  après, chevauchement partiel au début, chevauchement partiel à la fin, englobant et jointif.
  Ajout de tests de service pour les ressources absentes, l'item indisponible et l'annulation
  d'une réservation non active.
- Vérifié : `docker compose run --rm backend pytest` donne 62 tests verts.
- Fait par Rémy : `borrower_id` ajouté dans `frontend/app/api_client.py` et fixé à 1 dans
  `frontend/app/routers/reservations.py` (`# TODO séance 5`). Vérifié dans le navigateur :
  réservation acceptée, chevauchement refusé avec « Le créneau demandé est déjà réservé », cas
  jointif accepté. Cas de chevauchement rejoués avec `curl` (`docs/cas-tests-chevauchement.md`),
  review de la verticale avec la grille du prof (`docs/review-couches.md`), avec l'aide de Claude
  pour la mise en forme.

## 2026-10-30 · Séance 5, étape 0

- Fait par Rémy : PyJWT, pydantic[email] et python-multipart ajoutés au backend, JWT_SECRET (factice) et JWT_EXPIRE_MINUTES dans .env.example, vrai secret généré avec openssl rand -hex 32 dans mon .env, jwt_secret obligatoire dans Settings, COOKIE_SECURE dans le service frontend.
- Vérifié : aucune variable JWT dans le conteneur frontend, .env absent de git status.

## 2026-10-30 · TP séance 5, étape 1

- Fait par : GitHub Copilot (mode Agent).
- Création de `backend/app/core/security.py` avec PBKDF2-HMAC-SHA256, sel aléatoire,
  coût inclus dans le condensat et comparaison en temps constant.
- Ajout de tests unitaires sans base ni client HTTP, ainsi que du prompt de l'étape dans
  `docs/tp/seance-5/prompts.md`.
- Vérifié : les tests ciblés et les 66 tests de la suite backend passent.
- Fait par Rémy : questions de compréhension de l'étape 1 vérifiées dans le conteneur. Un hachage prend 0,050 s sur mon Mac (coût voulu contre la force brute), deux hachages du même mot de passe diffèrent grâce au sel stocké dans la chaîne pbkdf2_sha256$600000$sel$condensat.

## 2026-10-30 · Séance 5, étape 2

- Fait par : GitHub Copilot (mode Agent).
- Ajout de l'inscription en couches : schémas utilisateur, repository, exception métier, service
  de hachage et route `POST /auth/register`.
- Ajout de tests pour l'inscription valide, le condensat PBKDF2 en base, l'email déjà utilisé et
  les validations d'email et de mot de passe.
- Vérifié : `docker compose run --rm backend pytest` donne 71 tests verts.
- Vérifié par Rémy avec curl : inscription valide 201 (ni password ni password_hash dans la réponse), même email 409, email invalide 422, mot de passe de 4 et de 200 caractères 422, comptes alice@esiee.fr et bob@esiee.fr créés, condensats pbkdf2 en base. Remarque : les réponses 422 renvoient la valeur saisie dans « input », mot de passe compris.

## 2026-10-30 · Séance 5, étape 3

- Fait par : GitHub Copilot (mode Agent).
- Ajout de la création et du décodage de JWT HS256, de l'authentification dans `AuthService`
  et de la route `POST /auth/login`.
- Ajout des tests de connexion réussie et d'identité d'erreur pour un mauvais mot de passe ou
  un email inexistant.
- Vérifié : `docker compose run --rm backend pytest` donne 75 tests verts. Le jeton décodé
  contient `sub`, `iat` et `exp`, et les deux échecs de connexion renvoient le même `401`,
  le même corps et `WWW-Authenticate: Bearer`.
- Vérifié par Rémy avec curl : connexion d'Alice 200 (expires_in 3600), payload lu sans clé limité à sub, iat et exp, expiration une heure après la connexion (date -r), mauvais mot de passe et email inexistant donnent le même 401 avec WWW-Authenticate: Bearer.

## 2026-10-30 · Séance 5, étape 4

- Fait par : GitHub Copilot (mode Agent).
- Ajout de `get_current_user` et de l'alias `CurrentUser` dans `backend/app/api/deps.py`.
  Le jeton est décodé par `decode_access_token`, puis l'utilisateur est relu par
  `UserRepository`. L'absence de jeton, un jeton bidon et un utilisateur absent donnent le
  même 401 avec `WWW-Authenticate: Bearer`.
- Ajout de `GET /auth/me`. Les lectures d'items restent publiques. Les écritures d'items et
  toutes les routes de réservations exigent un jeton. L'owner et l'emprunteur sont pris dans
  l'utilisateur connecté.
- `ItemCreate`, `ItemUpdate` et `ReservationCreate` ne déclarent plus les identifiants
  d'identité. Les services reçoivent l'utilisateur connecté.
- Tests modifiés :
  - `tests/conftest.py` : ajout d'un client authentifié et d'un client brut ; les fixtures
    `item_velo` et `reservation_active` n'envoient plus les identifiants retirés.
  - `tests/test_auth.py` : les tests d'inscription et de connexion utilisent le client brut,
    car le client par défaut est désormais authentifié ; ajout des cas `/auth/me` avec et sans
    jeton.
  - `tests/test_items.py` : les créations et le remplacement n'envoient plus `owner_id`, et
    le cas d'un `owner_id` fourni vérifie maintenant `422` pour champ interdit.
  - `tests/test_reservations.py` : les requêtes et les constructions de schéma n'envoient plus
    `borrower_id`; les tests de service passent l'utilisateur connecté explicitement.
  - `tests/test_schemas.py` : les créations de réservation n'envoient plus `borrower_id`.
- Vérifié : `docker compose run --rm backend pytest` donne 77 tests verts. Un avertissement de
  dépréciation `anyio` déjà présent persiste, sans échec de test.
- Vérifié par Rémy avec curl : connexion d'Alice 200 (expires_in 3600), payload lu sans clé limité à sub, iat et exp, expiration une heure après la connexion (date -r), mauvais mot de passe et email inexistant donnent le même 401 avec WWW-Authenticate: Bearer.
- Vérifié par Rémy avec curl : POST /items sans jeton et avec un jeton bidon donnent le même 401 avec WWW-Authenticate: Bearer, avec le jeton d'Alice 201 et owner_id 2 venu du jeton, GET /auth/me renvoie Alice.

## 2026-10-30 · Séance 5, étape 5

- Fait par : GitHub Copilot (mode Agent).
- `ItemService` refuse le remplacement, la modification et la suppression d'un item si
  l'utilisateur connecté n'en est pas le propriétaire, avec `AccesRefuse`.
- `ReservationService` vérifie que l'utilisateur est l'emprunteur ou le propriétaire de
  l'item avant de vérifier que la réservation est active. L'ordre reste 404, 403 puis 409.
- Les routers transmettent seulement l'utilisateur connecté au service. Les contrôles de
  propriété restent dans les services.
- Tests ajoutés : Bob reçoit 403 pour PUT, PATCH et DELETE sur l'item d'Alice, sans modification ;
  un tiers ne peut pas annuler une réservation ; l'emprunteur et le propriétaire le peuvent ;
  le service refuse directement la suppression d'un item appartenant à un autre utilisateur.
- Vérifié : `docker compose run --rm backend pytest` donne 83 tests verts. Un avertissement de
  dépréciation `anyio` déjà présent persiste, sans échec de test.
- Vérifié par Rémy avec curl : avant correction, Bob supprimait l'item d'Alice (204). Après correction, Bob reçoit 403 en suppression et en modification, Alice supprime son item (204).
- Note sur l'historique : le commit 2c68216 porte par erreur le message de l'étape 3 (commande lancée deux fois), il contient en réalité le code de l'étape 4.

## 2026-10-30 · Séance 5, étape 6

- Fait par : GitHub Copilot (mode Agent).
- `tests/conftest.py` : ajout de `bob`, `client_alice` et `client_bob` avec des instances distinctes
  de `TestClient`, chacune portant le jeton de son utilisateur.
- `tests/test_items.py`, `tests/test_reservations.py` et `tests/test_auth.py` : matrice paramétrée
  pour les accès anonymes, du propriétaire et d'un autre utilisateur sur les routes concernées.
  Le test `owner_id` interdit vérifie aussi qu'aucun item de Bob n'est créé.
- Le test paramétré du login et le test de service `AccesRefuse` ont été conservés sans duplication.
- Vérifié : `docker compose run --rm backend pytest -v` donne 100 tests verts. Un avertissement de
  dépréciation `anyio` déjà présent persiste, sans échec de test.
- Expérience de Rémy pour juger la suite : route DELETE /items/{id} rendue temporairement non protégée (plus de CurrentUser), 2 tests échouent (anonyme attendu 401, Bob attendu 403), le cas du propriétaire passe. Route remise avec git checkout, 100 tests verts.

## 2026-10-30 · TP séance 5, étape 7

- Fait par : GitHub Copilot (mode Agent).
- Le frontend transmet le JWT en paramètre de l'`ApiClient`, sans le stocker dans l'instance.
- Ajout des pages d'inscription, de connexion et de déconnexion avec cookie `HttpOnly`,
  `SameSite=Lax`, `Secure` configurable et durée alignée sur `expires_in`.
- Les `401` suppriment le cookie et redirigent vers la connexion avec un retour local sécurisé.
- Les créations d'items, réservations, lectures de réservations et annulations transmettent le
  jeton ; les identifiants provisoires ont été supprimés.
- Vérifié : compilation Python, contrôle d'espaces et recherche d'adresses backend en dur.
- Vérifié par Rémy dans le navigateur : cookie access_token HttpOnly et SameSite=Lax, réservation déconnecté renvoyée vers la connexion, /connexion?suivant=https://example.com reste sur le site, Alice (fenêtre normale) et Bob (navigation privée) créent chacun un item avec le bon owner_id en base.
- Corrigé par Rémy : la page de détail d'un item ne charge les réservations que si l'utilisateur est connecté (GET /items/{id} reste public), et après un 401 sur un formulaire POST, suivant pointe vers la page d'origine (en-tête Referer) au lieu de la route POST, qui donnait une 405 après connexion.

## 2026-10-30 · Séance 5, étape 8

- Fait par Rémy : 8.1 avec JWT_SECRET=secret, jeton forgé à la main (sub de Bob, signé avec « secret ») accepté par /auth/me, qui répond Bob. Avec le vrai secret remis, le même jeton donne 401. 8.2 avec JWT_EXPIRE_MINUTES=1, /auth/me répond 200 puis 401 après 70 secondes, et le cookie expire en même temps dans le navigateur (max_age = expires_in). 8.3 compte carol@esiee.fr supprimé en base, son ancien jeton donne 401. Secret et expiration remis à leur valeur, .env sauvegardé hors du dépôt pendant les expériences.
- Fait par Rémy : relecture finale avec la liste du prof (21 points OK) et recherche de secrets oubliés, lignes restantes expliquées dans docs/tp/seance-5/relecture-finale.md (mis en forme avec l'aide de Claude). .env absent de l'historique.

## 2026-10-30 · Contrainte EXCLUDE sur les réservations

- Fait par Rémy : `ExcludeConstraint` ajoutée au modèle `Reservation`. `alembic revision --autogenerate` a produit une migration vide (Alembic ne détecte pas les contraintes EXCLUDE), migration 282ac4d65b77 écrite à la main en SQL avec `op.execute` (btree_gist + reservations_active_no_overlap).
- Vérifié par Rémy : aucun chevauchement actif en base avant la migration (0 rows), upgrade puis downgrade puis upgrade, contrainte visible dans `\d reservations`, `alembic check` sans opération. Tests en échec avant la correction (bigint has no default operator class for access method "gist", la base de test est créée par create_all).
- Fait par GitHub Copilot (mode Agent), prompt dans docs/features/01-pas-de-double-reservation/prompts.md : btree_gist dans la fixture engine, traduction de la contrainte en ConflitMetier (409) dans un savepoint du repository, 4 tests (chevauchement direct refusé, accepté si l'autre est annulée, jointif accepté, course simulée qui renvoie 409).
- Fait par Rémy : review du code de Copilot, condition sur `constraint_name` simplifiée. Mutation avec un faux nom de contrainte, test_course_sur_la_contrainte_exclude_renvoie_409 en échec, puis 104 tests verts.
- Fait par Rémy : vraie course entre deux sessions psql. B reste bloqué tant que A n'a pas validé, puis il est refusé par reservations_active_no_overlap. Détails dans docs/features/01-pas-de-double-reservation/contrainte-exclude.md (mis en forme avec l'aide de Claude).

## 2026-11-07 · Attaque temporelle sur le login

- Fait par Rémy : branche `fix/login-temps-constant`. Mesure avec curl, email inconnu environ 0,006 s contre environ 0,052 s pour un mauvais mot de passe.
- Fait par GitHub Copilot (mode Agent), prompt à la fin de docs/tp/seance-5/prompts.md : condensat factice calculé au chargement de app/services/auth.py et vérifié quand l'email n'existe pas, test espion sur verify_password.
- Vérifié par Rémy : même mesure après correction, environ 0,051 s dans les deux cas. 105 tests verts. Mutation (appel au condensat factice supprimé), le test espion échoue, puis 105 tests verts.
- Remarque de Rémy : l'inscription révèle toujours si un email existe (409), limite gardée et expliquée dans docs/tp/seance-5/attaque-temporelle.md (mis en forme avec l'aide de Claude).

## 2026-11-07 · Erreurs documentées dans OpenAPI

- Fait par GitHub Copilot (mode Agent), prompt à la fin de docs/tp/seance-1/prompts.md : schéma ErreurRead, réponses communes ERREUR_401 à ERREUR_409, responses= sur les 14 routes concernées, test paramétré sur /openapi.json.
- Fait par Rémy : tableau route → codes demandé avant toute modification, comparé au code réel avec Claude (14 lignes justes), puis validé. Review : `responses={}` vide sur GET /items retiré.
- Vérifié par Rémy : 119 tests verts. Mutation (404 retiré de GET /items/{item_id}), le cas paramétré correspondant échoue, puis 119 tests verts.
- Remarques de Rémy notées dans le SUIVI : PATCH /reservations/{id} ignore le contenu du corps, toutes les réservations sont lisibles par un utilisateur connecté.
- Review Copilot (Lite) sur la PR #2 : le test vérifiait seulement la présence des codes. Remarque acceptée en partie par Rémy, le test vérifie maintenant que chaque erreur référence ErreurRead (mutation : modèle retiré du 404, 8 cas échouent). Vérification de la description refusée, texte d'affichage qui rendrait le test fragile.

## 2026-11-12 · Lint et CI

- Fait par GitHub Copilot (mode Agent), prompt dans docs/qualite/prompts.md : ruff.toml, workflow .github/workflows/ci.yml (jobs lint, tests sur postgres:16 avec alembic upgrade head et alembic check, build avec docker compose build), section Qualité du README.
- Fait par Rémy : workflow relu avant le push. Lint lancé en local dans un conteneur python:3.12-slim, 10 erreurs (9 imports mal triés, 1 timezone.utc). Premier push volontairement sans correction : sur la PR, lint en échec, tests et build verts.
- Fait par Rémy : `ruff check --fix`, diff relu (imports regroupés, `timezone.utc` remplacé par `UTC`, aucune logique modifiée), 119 tests verts, frontend toujours démarré, puis CI verte sur la PR.

## 2026-11-22 · Séance 6, étape 0

- Fait par GitHub Copilot (mode Agent), prompt dans docs/tp/seance-6/prompts.md : création de AGENTS.md avec les conventions communes, remplacement de CLAUDE.md par @AGENTS.md, suppression de .github/copilot-instructions.md.
- Fait par GitHub Copilot (mode Agent) : création de docs/tp/seance-6/prompts.md avec le titre, la ligne d'en-tête et le prompt complet sous « Étape 0 : AGENTS.md ».
- Vérifié par GitHub Copilot (mode Agent) : AGENTS.md compte 52 lignes et les quatre fichiers demandés correspondent au contenu attendu.
- Fait par Rémy : review de AGENTS.md. Ajouts (le nom de l'agent dans le journal n'est plus figé sur Copilot, conventions de tests, emplacement des features et des templates, points « À savoir expliquer »), points-virgules retirés, 57 lignes au final.
- Corrigé par Rémy : Copilot avait remplacé tout le résumé « En cours » de SUIVI.md par une seule ligne sur l'étape 0. Résumé restauré.
- Fait par Rémy : étapes 1 et 2 de la séance 6. Templates du prof copiés dans docs/templates/. Skill .github/skills/fiche-feature/SKILL.md repris du modèle du prof, avec 5 règles ajoutées (un critère de refus par story, critères sans route ni code HTTP, identifiants AC repris dans les noms de tests, statut validé seulement par Rémy, aucun autre fichier touché). Agents .github/agents/planificateur.agent.md (modèle du prof) et relecteur.agent.md (lecture, recherche, seule commande autorisée : les tests, checklist du prof, format fichier:ligne). Rédigés avec l'aide de Claude.
- Fait par GitHub Copilot (mode Agent), avec le skill fiche-feature : questions sur le problème, les droits, le moment, les refus et le hors périmètre, puis docs/features/avis/fiche.md. Il a relevé seul le prérequis : le statut terminee existe mais aucune action ne permet de l'atteindre.
- Fait par Rémy : réponses aux questions du skill, relecture de la fiche. Corrigé : AC-02.3 sans condition d'emprunteur ni de réservation terminée (contredisait AC-02.6 et AC-02.7), risque de performance qui contredisait le calcul à la lecture, auteurs. Décisions de la section 7 prises avec l'aide de Claude, questions ouvertes tranchées, fiche passée à validée.
- Fait par GitHub Copilot (mode Plan), en suivant .github/agents/planificateur.agent.md : plan de la feature avis. Les agents personnalisés n'apparaissent pas dans le chat de ma version de VS Code, d'où le mode Plan avec le fichier de l'agent comme consignes. L'approbation du plan a échoué (fichier interne introuvable), plan écrit en mode Interactive dans docs/features/avis/plan.md.
- Fait par Rémy : relecture du plan avec la checklist du prof, 10 défauts renvoyés au planificateur. Les plus importants : prérequis (clôture) en étape 2 au lieu de 1, commandes de vérification avec backend/tests/ qui ne trouvent pas les fichiers dans le conteneur, list.html hors MVP, pas de ON DELETE CASCADE (supprimer un objet aurait donné une 500), frontend qui dépendait d'une information jamais fournie par l'API. Corrections vérifiées, plan passé à validé.
- Fait par GitHub Copilot (mode Agent) : étape 1 du plan avis, POST /reservations/{id}/cloturer (ReservationService.complete, 404 puis 403 puis 409), tests test_ac_01_1 à test_ac_01_5, cas OpenAPI. Fichiers modifiés tous prévus par le plan.
- Fait par Rémy : review du diff, condition « item is None » supprimée (code mort : la clé étrangère garantit l'objet, et l'erreur aurait été masquée en 403), remplacée par reservation.item.owner_id. Mutation (vérification du propriétaire retirée) : test_ac_01_3 échoue, puis 126 tests verts.
- Fait par GitHub Copilot (mode Agent) : étape 2 du plan avis, modèle Avis, relation avec Reservation, nettoyage des fixtures, migration cf49f5158107 (avis_reservation_uq, avis_note_ck, avis_commentaire_ck, ON DELETE CASCADE), 3 tests en base. Il a demandé l'autorisation de créer tests/test_avis.py, absent de la liste de l'étape : oubli du plan que nous n'avions pas vu.
- Fait par Rémy : relecture de la migration. created_at nullable et sans valeur par défaut (toujours NULL), alors que users et items ont now() et NOT NULL. Migration seulement locale : downgrade, correction du modèle et de la migration, upgrade, alembic check sans opération. Vérifié dans psql. Mutation (contrainte UNIQUE retirée du modèle) : test_ac_02_8 échoue, puis 130 tests verts.
- Fait par GitHub Copilot (mode Agent) : étape 3 du plan avis, POST /reservations/{id}/avis (AvisCreate avec note strict entre 1 et 5 et commentaire de 500 caractères au plus, AvisService 404 puis 403 puis 409, AvisRepository avec savepoint et IntegrityError), router avis inclus dans main.py, tests test_ac_02_1 à test_ac_02_10.
- Fait par Rémy : review. Copilot avait remis le double getattr sur exc.orig.diag, déjà simplifié dans repositories/reservation.py à la PR de la contrainte EXCLUDE : simplifié de nouveau, et convention ajoutée à AGENTS.md pour que l'agent ne le refasse plus. AvisRead.model_validate inutile retiré du router (response_model fait la conversion). Mutation (vérification de l'emprunteur retirée) : test_ac_02_6 échoue.
- Fait par Rémy : aucun test ne protégeait la traduction de IntegrityError (mutation restée verte en théorie). Test test_ac_02_8_course_simulee_renvoie_409 demandé à Copilot, hors plan. Mutation (traduction retirée) : le test échoue, puis 147 tests verts.
- Fait par GitHub Copilot (mode Agent) : étape 4 du plan avis, AvisRepository.reputation (une requête AVG et COUNT avec jointures reservations et items), ItemDetail avec reputation_moyenne et reputation_nombre sur GET /items/{id}, arrondi ROUND_HALF_UP à une décimale, tests test_ac_03_1 à test_ac_03_3.
- Fait par Rémy : review, 4 défauts renvoyés. routers/items.py modifié hors plan sans me demander malgré la consigne (modification nécessaire, gardée, l'agent a reconnu l'oubli). setattr sur l'objet SQLAlchemy remplacé par un ItemDetail construit. Dépendance AvisRepository rendue obligatoire (le repli allait chercher la session dans un autre repository). selectinload ajouté sans raison dans ItemRepository.get annulé. Mutation (filtre sur le propriétaire retiré) : test_ac_03_3 échoue, puis 150 tests verts.
- Fait par GitHub Copilot (mode Agent) : étape 5 du plan avis, frontend (réputation sur le détail, bouton Clôturer pour le propriétaire d'une réservation active, formulaire d'avis pour l'emprunteur d'une réservation terminée, utilisateur courant lu par /auth/me). Fichiers modifiés tous prévus par le plan.
- Vérifié par Rémy, recette dans le navigateur avec deux comptes créés par l'API : « Aucun avis » en visiteur, clôture par le prêteur, avis 4 publié par l'emprunteur, « 4.0/5 (1 avis) » affiché, second avis refusé avec message, réputation visible sans connexion.
- Vérifié par Rémy, étape 6 du plan (recette finale) : un test au moins pour chacun des 18 critères, 150 tests verts. Lint : 3 imports mal triés introduits par Copilot aux étapes 2 et 4, alors que la commande de lint est dans AGENTS.md. Corrigés avec ruff --fix. Une consigne écrite n'est pas une garantie : la CI aurait bloqué la PR.
- Fait par GitHub Copilot (mode Plan), en suivant .github/agents/relecteur.agent.md : revue de feature/avis dans une conversation neuve, 8 défauts remontés.
- Fait par Rémy : décisions sur la revue dans docs/features/avis/review.md (mis en forme avec l'aide de Claude). 2 faux positifs sur le 401 du frontend, traité par le gestionnaire global de la séance 5, vérifiés par un POST sans cookie (303 vers /connexion). 6 écarts de périmètre écartés : livrables des étapes 0 à 2 que le TP fait faire sur cette branche.

## 2026-11-22 · Feature demande de prêt : fiche

- Fait par Rémy : projet en solo validé par l'enseignant, PostgreSQL 16 conservé (README et SUIVI).
- Fait par GitHub Copilot (mode Agent), avec le skill fiche-feature : questions de cadrage, puis docs/features/demande-pret/fiche.md (5 user stories, 33 critères). Il a relevé seul le risque de deux acceptations simultanées du même créneau.
- Fait par Rémy : réponses aux questions, relecture de la fiche. Corrigé : AC-02.1 qui décrivait deux objets (demande acceptée et réservation), métrique sur une expiration hors périmètre, bénéfice de US-04, AC-05.4 en doublon de AC-05.3. Ajouté : le propriétaire voit le nom de l'emprunteur (AC-05.5), absent alors que c'est le problème de départ. Décisions de la section 7 prises avec l'aide de Claude, fiche passée à validée.
- Fait par GitHub Copilot (mode Plan), en suivant .github/agents/planificateur.agent.md : plan de la feature demande de prêt en 8 étapes. Il avait mis lui-même le statut à validé.
- Fait par Rémy : relecture du plan, 12 remarques renvoyées au planificateur. Les plus graves : passer la création en attente cassait tous les tests qui supposent une réservation active (fixture reservation_active, chevauchements, annulation, clôture, avis, réputation) et conftest.py n'était pas dans le plan ; l'acceptation est une mise à jour du statut, sans traduction de IntegrityError elle aurait donné une 500 en cas de course ; trois faux tests backend pour des boutons du frontend, rattachés honnêtement à la recette manuelle. Corrections vérifiées par un script, plan passé à validé.

## 2026-12-03 · Feature demande de prêt : étape 1

- Fait par GitHub Copilot (mode Agent) : étape 1 du plan. Statuts en_attente et refusee ajoutés à statut_valide, contrainte reservations_pending_no_overlap (même objet, même emprunteur, demandes en attente) dans le modèle et dans la migration ec5c1c72ff38, complétée à la main car autogenerate ne voit ni le CHECK modifié ni l'EXCLUDE. 3 tests en base ajoutés et 1 test existant renommé pour le relier à AC-02.6, d'où 153 tests et non 154. Migration non appliquée, comme demandé.
- Fait par Rémy : relecture de upgrade et downgrade. Deux défauts du plan relevés. backend/app/schemas/reservation.py manquait dans les fichiers de l'étape alors que le plan demande d'étendre le Literal : Copilot l'a laissé intact, et la lecture d'une demande en attente aurait donné une 500. La conversion du downgrade demandée dans ma remarque 6 n'avait jamais été reportée dans l'étape. Literal corrigé par moi.
- Vérifié par Rémy : les tests construisent la base avec create_all depuis le modèle, ils ne prouvent donc rien sur la migration. Migration appliquée, alembic check sans opération. Réservation 10 passée à refusee puis downgrade : elle devient annulee. Upgrade et alembic check de nouveau propres. Le downgrade perd la différence entre refus et annulation, choix assumé.
- Fait par Rémy : mutation, borrower_id retiré de la contrainte des demandes en attente dans le modèle. test_ac_01_9 échoue car deux emprunteurs ne peuvent plus demander le même créneau. Mutation annulée, 153 tests verts, lint propre.

## 2026-12-03 · Feature demande de prêt : étape 2, adaptation des tests

- Fait par GitHub Copilot (mode Agent) : fixture `reservation_active` créée directement en base
  comme réservation active de Bob sur l'objet d'Alice ; ajout de `client_charlie` ; matrices
  d'annulation distinguant propriétaire, emprunteur, tiers et visiteur. Les helpers d'avis
  créent maintenant une réservation active de Bob avant clôture ou annulation.
- Fait par GitHub Copilot (mode Agent) : suppression du test de création devenu redondant,
  remplacement du test de course actif par `test_ac_01_8_course_simulee_renvoie_409` sur la
  contrainte des demandes en attente. Aucun fichier de `backend/app/` modifié pendant cette
  adaptation.
- Vérifié : 77 tests de réservations et d'avis, puis la suite complète avec 163 tests réussis ;
  commande Ruff d'AGENTS.md réussie. Un avertissement de dépréciation Starlette reste présent.
- Fait par GitHub Copilot (mode Agent), temps 1 : POST /reservations crée une demande en_attente, has_pending_overlap, traduction de reservations_pending_no_overlap dans le repository, 403 sur son propre objet, tests test_ac_01_1 à test_ac_01_9. Suite lancée sans rien corriger : 19 échecs et 26 erreurs listés.
- Fait par Rémy : étape découpée en deux temps pour voir ce qui casse avant toute correction. La liste a révélé un trou des anciens tests : la fixture reservation_active faisait réserver Alice sur son propre objet, la matrice d'annulation ne distinguait donc pas propriétaire et emprunteur. Décision : réservation active créée en base avec Bob comme emprunteur, tiers joué par Charlie. Test de course remplacé par un test sur la contrainte des demandes en attente, pour que la traduction en 409 reste protégée. La course sur les réservations actives revient à l'étape 3.
- Fait par Rémy : review du diff, 4 corrections. Le service vérifiait l'objet indisponible (409) avant le propre objet (403), remis dans l'ordre 404, 403, 409 du reste du projet. test_ac_01_7 utilisait une réservation active d'Alice sur son propre objet, situation interdite par la nouvelle règle, remplacée par Charlie. Vérification de item_id remise dans test_ac_01_1. Paramètre db inutile retiré de test_ac_02_7. Accepté sans correction : test_avis.py recopie le code de la fixture au lieu de la réutiliser.
- Fait par Rémy : mutation, vérification du propriétaire retirée du service. test_ac_01_5 et le cas client_alice de la matrice de création échouent. Mutation annulée, 163 tests verts, lint propre.

## 2026-12-03 · Feature demande de prêt : étape 3

- Fait par GitHub Copilot (mode Agent) : étape 3 du plan. ReservationService.accept (404, puis 403 sur reservation.item.owner_id, puis 409 sur le statut et sur le créneau), ReservationRepository.activate avec le changement de statut dans le begin_nested() et la traduction de reservations_active_no_overlap seulement, route POST /reservations/{id}/accepter, tests test_ac_02_1 à test_ac_02_6 et cas OpenAPI. Il n'a touché ni aux docs ni à d'autres fichiers.
- Fait par Rémy : consigne sur le savepoint donnée dans le prompt. Si l'objet est modifié avant d'ouvrir le savepoint, l'erreur part à l'ouverture du savepoint, hors du try, et donne une 500.
- Fait par Rémy : review, deux cas manquants ajoutés à la main. L'emprunteur ne peut pas accepter sa propre demande (403), seul un tiers était testé. Accepter une demande laisse les autres demandes du même créneau en attente, écrit dans les points à savoir expliquer du plan mais sans test.
- Fait par Rémy : mutation, traduction de l'erreur retirée de activate(). Seul test_ac_02_6_acceptation_concurrente_renvoie_409 échoue, sur une IntegrityError brute qui donnerait une 500. Le test du créneau devenu occupé passe grâce au contrôle Python. Le test de course est donc le seul à protéger le savepoint. Mutation annulée, 173 tests verts, lint propre.

## 2026-12-03 · Feature demande de prêt : étapes 4 et 5

- Fait par GitHub Copilot (mode Agent) : étape 4, ReservationService.reject (404, 403 sur le propriétaire, 409 si la demande n'est plus en attente), passage à refusee par update_status, route POST /reservations/{id}/refuser, tests test_ac_03_1 à test_ac_03_5 et cas OpenAPI. 181 tests.
- Fait par GitHub Copilot (mode Agent) : étape 5, ReservationService.withdraw (404, 403 si l'utilisateur n'est pas l'emprunteur, 409), passage à annulee sans suppression, route POST /reservations/{id}/retirer, tests test_ac_04_1 à test_ac_04_5, test du 409 de /annuler sur une demande en attente, cas OpenAPI. 190 tests.
- Fait par Rémy : prompts des étapes 4 et 5 écrits avec les cas oubliés par l'agent à l'étape 3 (l'autre partie de la demande reçoit aussi 403, statuts déjà traités paramétrés, vérification en base). Relecture des deux diffs sans correction à faire. Un prompt précis évite les corrections après coup.
- Fait par Rémy : mutation de l'étape 4, reject vérifie l'emprunteur au lieu du propriétaire. test_ac_03_1, test_ac_03_4 et les 3 cas de test_ac_03_5 échouent (Alice reçoit 403 avant le contrôle du statut). Mutation de l'étape 5, withdraw vérifie le propriétaire au lieu de l'emprunteur. test_ac_04_1, test_ac_04_4 et les 3 cas de test_ac_04_5 échouent. Mutations annulées, 190 tests verts, lint propre.

## 2026-12-03 · Feature demande de prêt : étapes 6 et 7, recette

- Fait par GitHub Copilot (mode Agent) : étape 6. Dépendance d'utilisateur facultatif dans deps.py (sans jeton, visiteur, jeton invalide, 401), règle de visibilité unique dans la requête SQL (active, ou emprunteur, ou propriétaire de l'objet, visiteur limité aux actives), filtre avant offset et limit, une seule requête avec jointures, ReservationRead construit sans setattr, borrower_id masqué pour les tiers, nom de l'emprunteur réservé au propriétaire, 404 sur GET /reservations/{id} si la réservation n'est pas visible. Tests test_ac_05_1 à test_ac_05_5 et 3 tests en plus. 198 tests.
- Fait par Rémy : avant le prompt, deux oublis du plan relevés. backend/app/api/deps.py absent des fichiers alors que la route doit accepter un visiteur. GET /reservations/{id} hors du plan alors que tout utilisateur connecté pouvait y lire la demande en attente d'un autre. Décision : masquer aussi borrower_id pour les tiers, car un numéro d'utilisateur se retrouve à côté du nom du propriétaire dans la liste des objets.
- Fait par Rémy : relecture ligne par ligne, rien à corriger. test_ac_05_3 utilise limit=1 pour prouver que le filtre passe avant la pagination, test_ac_05_1 compte les requêtes SQL. Limite acceptée : un tiers qui tente d'accepter la demande d'un autre reçoit 403 (exigé par AC-02.4) alors que la lecture renvoie 404, l'action révèle donc que la demande existe.
- Fait par Rémy : mutations de l'étape 6. Nom de l'emprunteur donné à tout le monde : test_ac_05_2 et test_ac_05_4 échouent. Visiteur qui voit toutes les réservations : test_ac_05_4 échoue. Mutations annulées.
- Fait par GitHub Copilot (mode Agent) : étape 7. Actions accepter, refuser et retirer dans api_client.py et routers/reservations.py, réservations chargées sans jeton pour le visiteur, libellés de statut, nom de l'emprunteur pour le propriétaire, boutons selon le rôle et le statut, bouton Annuler réservé à l'emprunteur et au propriétaire, nouveau message de confirmation.
- Fait par Rémy : piège signalé dans le prompt, routers/items.py ne chargeait les réservations qu'avec un jeton, le visiteur n'aurait jamais vu les créneaux actifs. Relecture : régression trouvée. Copilot attrapait le 401 à 5 endroits au lieu de le laisser au gestionnaire global de la séance 5, une session expirée affichait un message au lieu de renvoyer vers la connexion. La consigne venait du plan et de mon prompt. Corrigé à la main.
- Vérifié par Rémy, recette dans le navigateur avec trois comptes créés par l'API (Alice, Bob, et un nom piégé <b>Charlie</b>) et un visiteur en navigation privée. Demande de Bob en attente avec le bon message, demande de Charlie sur le même créneau acceptée par l'API, chacun ne voit que sa demande, visiteur sans aucune demande, Alice voit les deux noms (le nom piégé s'affiche en texte), acceptation de Bob, acceptation de Charlie refusée avec message de conflit, refus de Charlie, retrait d'une demande de Bob, visiteur renvoyé vers la connexion en envoyant le formulaire. Tous les critères vérifiés, dont AC-05.6 à AC-05.8 sans test automatique.
- Remarques de recette : la case Disponible est décochée par défaut à la création d'un objet (choix de la séance 4), le premier essai a donc donné « Item 9 indisponible », ce qui a vérifié AC-01.4. Le message d'erreur d'une action s'affiche sous le formulaire de demande, loin du bouton cliqué.

## 2026-12-03 · Feature demande de prêt : contrôle final et revue

- Vérifié par Rémy, étape 8 : migration appliquée, alembic check sans opération, 198 tests verts, lint propre. Script de contrôle critère par test : les tests de la feature avis portent les mêmes numéros (test_ac_01_1, test_ac_02_1...) et faussent le résultat. Couverture vérifiée nom par nom : les 30 critères testables ont chacun un test de la feature, AC-05.6 à AC-05.8 vérifiés en recette. Convention de nommage à corriger au début de la feature 03.
- Fait par GitHub Copilot (mode Plan), en suivant .github/agents/relecteur.agent.md : revue de feature/demande-pret dans une conversation neuve, 3 défauts remontés.
- Fait par Rémy : décisions sur la revue dans docs/features/demande-pret/review.md (mis en forme avec l'aide de Claude). Downgrade avec perte et absence de tests du frontend écartés (choix de ma relecture du plan). Ligne README hors périmètre acceptée mais gardée. Le relecteur n'a vu aucun des défauts trouvés pendant ma revue étape par étape.
- Fait par Rémy : PR #5 ouverte. CI verte. Revue Copilot en niveau Lite sans remarque, verdict « Needs a closer look » sur la migration et la course, déjà vérifiées en conditions réelles (réponse dans la PR et dans review.md). SUIVI et README mis à jour avant la fusion.

## 2026-12-03 · Feature tableau de bord : préparation

- Fait par Rémy : convention de nommage des tests corrigée dans AGENTS.md et dans le skill fiche-feature, avec le nom de la feature dans le nom du test. Raison : à la fin de la feature demande de prêt, le contrôle critère par test comptait des tests de la feature avis, numérotés pareil.

## 2026-12-03 · Feature tableau de bord : fiche

- Note sur la feature demande de prêt : les relectures des diffs ont été faites avec l'aide de Claude (chat), qui a signalé une partie des défauts (ordre 403 et 409 à l'étape 2, tests manquants à l'étape 3, 401 à l'étape 7, mélange des noms de tests à l'étape 8). J'ai lancé toutes les commandes, vérifié chaque point, décidé des corrections, fait les mutations et la recette. Même méthode pour cette feature.
- Fait par GitHub Copilot (mode Agent), avec le skill fiche-feature : trois séries de questions de cadrage, puis docs/features/tableau-de-bord/fiche.md (1 user story, 9 critères). Il a vu seul qu'aucune migration n'est nécessaire.
- Fait par Rémy : réponses aux questions (préparées avec l'aide de Claude), détail dans prompts.md. Relecture, 4 remarques renvoyées : réservation acceptée puis annulée qui sort du taux faute d'historique des statuts, jours calculés sur les dates prévues et réservations actives à venir, format du revenu, départage du tri. Copilot a supprimé la ligne de décision du départage au lieu de me la laisser : remise à la main. Décisions de la section 7 prises, fiche passée à validée.

## 2026-12-03 · Feature tableau de bord : plan

- Fait par GitHub Copilot (mode Plan), en suivant .github/agents/planificateur.agent.md : plan en 2 étapes. Le prompt reprenait les erreurs des plans précédents, et cette fois il les a évitées (fichiers de tests listés, pas de faux tests backend pour l'interface, 401 au gestionnaire global, test de l'objet sans réservation, du départage, de l'arrondi et du nombre de requêtes).
- Fait par Rémy : relecture, 5 remarques. Étape 1 trop grosse pour être relue et mutée (repository, service, schéma, route et 11 tests), découpée en 4 étapes. Type du revenu non précisé : Decimal de bout en bout, chaîne dans le JSON. AC-01.9 testé à moitié : test du paramètre owner_id ignoré ajouté. Légende exigée par le risque Interprétation de la fiche absente. Traces confiées à l'agent, retirées. Corrections vérifiées, plan passé à validé.

## 2026-12-03 · Feature tableau de bord : étape 1

- Fait par GitHub Copilot (mode Agent) : étape 1 du plan. StatsRepository.list_for_owner (une requête : LEFT OUTER JOIN, SUM(CASE) par statut, somme des durées des réservations active et terminee, GROUP BY objet, tri en base), StatsService (Decimal, revenu en quantize à deux décimales, taux en ROUND_HALF_UP ou None, total recalculé à partir des compteurs), fixture objets_alice, 8 tests au niveau du service.
- Fait par Rémy : relecture avec l'aide de Claude (chat). Tests bien construits : 1 acceptée sur 8 pour l'arrondi (12,5 % donne 13, round de Python donnerait 12), taux par objet de 50 % et 0 % pour distinguer ratio global (10 %) et moyenne (25 %), durées distinctes pour les statuts exclus, deux objets de même titre pour le départage. Faiblesse corrigée à la main : le test de l'objet sans réservation ne vérifiait que la première ligne, ajout du nombre de lignes. 206 tests, lint propre.
- Fait par Rémy : mutations. JOIN au lieu de LEFT JOIN : seul test_stats_ac_01_1_objet_sans_reservation_a_zero échoue (le piège de la requête R4 de la séance 3). Arrondi du banquier au lieu de ROUND_HALF_UP : seul test_stats_ac_01_3 échoue. Mutations annulées.

## 2026-12-03 · Feature tableau de bord : étapes 2 à 4

- Fait par GitHub Copilot (mode Agent) : étape 2. Schémas Pydantic construits à partir des dataclasses du service, route GET /stats avec CurrentUser et ERREUR_401, router inclus dans main.py, cas OpenAPI, 5 tests de l'API (aucun objet avec le JSON complet, 401 du visiteur, objets et réservations d'un autre prêteur absents, paramètre owner_id ignoré, revenu en chaîne "105.00" et "0.00"). 212 tests.
- Fait par Rémy : relecture avec l'aide de Claude (chat), rien à corriger. Mutations : filtre par propriétaire retiré dans la requête, les deux tests d'AC-01.9 échouent. Route qui utilise owner_id s'il est fourni (faille d'accès direct à l'identifiant d'un autre) : seul test_stats_ac_01_9_parametre_owner_id_ignore échoue. Mutations annulées.
- Fait par GitHub Copilot (mode Agent) : étape 3. get_stats dans api_client.py, route /tableau-de-bord sans try/except (401 laissé au gestionnaire global), lien dans le menu des utilisateurs connectés, tableau avec ligne Total, état vide, légende, taux « pas encore de décision », revenu affiché tel que reçu, titres échappés. Relecture : rien à corriger.
- Vérifié par Rémy, étape 4 : 212 tests, lint propre, chacun des 9 critères couvert par au moins un test de la feature (avec le préfixe stats, plus aucun test d'une autre feature ne se mélange au compte). Recette dans le navigateur avec les comptes de la recette précédente : Alice voit Vélo recette (3 demandes, 1 acceptée, 1 refusée, 1 annulée, 50 %, 5 jours, 25.00 €) et Tente recette sans demande (zéros, « pas encore de décision », 0.00 €), total et légende justes. Bob, qui a fait des demandes sur le vélo d'Alice mais n'a aucun objet, voit l'état vide. Visiteur renvoyé vers /connexion?suivant=/tableau-de-bord, sans lien dans le menu, puis ramené au tableau après connexion. curl avec le jeton d'Alice et owner_id de Bob : Alice reçoit ses propres objets.

## 2026-12-03 · Feature tableau de bord : revue

- Fait par GitHub Copilot (mode Plan), en suivant .github/agents/relecteur.agent.md : revue de feature/tableau-de-bord dans une conversation neuve. Rien sur le code, 2 remarques de périmètre (AGENTS.md et le skill modifiés hors du plan).
- Fait par Rémy : décisions dans docs/features/tableau-de-bord/review.md. Remarque acceptée mais changement gardé (prérequis de la feature, fait avant la fiche, tracé). Deuxième fois qu'un changement d'outillage passe dans une PR de feature : à l'avenir, une PR séparée. SUIVI et README mis à jour.

## 2026-12-03 · Fin de projet

- Fait par Rémy : PR #6 (tableau de bord) fusionnée après la revue Copilot en niveau Lite, sans remarque, et la CI verte.
- Vérifié par Rémy : lancement sur un clone propre dans /tmp (git clone, cp .env.example .env, docker compose up --build). Migrations jouées, inscription, connexion et tableau de bord fonctionnels.
- Fait par Rémy : docs/retour-experience.md, rédigé avec l'aide de Claude (chat) à partir de ce journal, relu et validé par moi. Il reprend la review de la séance 1 (8 OK sur 8) sans réécrire le fichier.

## 2026-12-03 · Correctif : suppression d'un objet

- Trouvé par Rémy pendant l'audit final, avec l'aide de Claude (chat) : supprimer un objet effaçait en cascade ses réservations et ses avis, vérifié par l'API (204, réservation de Bob disparue).
- Fait par GitHub Copilot (mode Agent) : 409 si l'objet a des réservations (requête EXISTS, ordre 404, 403, 409), 409 documenté dans OpenAPI, 3 tests. Aucun test existant n'attendait la cascade. 215 tests.
- Fait par Rémy : relecture sans correction, mutation (vérification retirée, les deux tests du 409 échouent), détail dans docs/correctifs/suppression-objet.md.
- Revue Copilot de la PR (Lite) : deux remarques « High » justes sur la course entre la vérification et le DELETE, une remarque « Low » écartée (convention de nommage des tests réservée aux critères d'une fiche).
- Fait par GitHub Copilot (mode Agent) : clé étrangère reservations.item_id en ON DELETE RESTRICT (migration 3d33d5a80723), traduction de l'erreur en 409 dans un savepoint, test de course. De lui-même, cascade ORM de Item.reservations remplacée par passive_deletes="all", sans quoi SQLAlchemy aurait effacé les réservations avant que la base ne refuse. 216 tests.
- Fait par Rémy : relecture de la migration avant application, upgrade, downgrade et alembic check vérifiés dans psql. Deux mutations (traduction retirée, cascade ORM remise) : seul le test de course échoue à chaque fois.

## 2026-12-03 · Finitions avant le rendu

- Fait par Rémy, après un audit complet du dépôt avec l'aide de Claude (chat) : suite rejouée sur PostgreSQL 16 (216 tests, couverture 98 %), migrations descendues jusqu'à la base vide puis remontées, parcours complet de bout en bout par le frontend. Le défaut trouvé (suppression d'un objet réservé) a été corrigé par la PR #8.
- Fait par Rémy : README (tableau des fonctionnalités remis dans l'ordre, méthode de travail à jour, AGENTS.md à la place de copilot-instructions.md supprimé à la séance 6, flow des features, état final), index de docs/, SUIVI réduit à l'état final, modèles du backend, fixtures et convention de nommage précisées dans AGENTS.md, coquille corrigée dans un nom de test (moitiees devient moities).

## 2026-12-11 · Feature recherche : fiche

- Fait par Claude Code (Opus 5.5), avec le skill fiche-feature : lecture du code des objets (modèle, repository, router, client et page du frontend, conftest.py), trois séries de questions de cadrage (problème et utilisateurs, cas de refus, périmètre), puis docs/features/recherche/fiche.md rédigée à partir des réponses de Rémy (3 user stories, 19 critères). Prérequis signalés : extensions unaccent et pg_trgm absentes, unaccent() non immuable donc inutilisable directement dans un index, base de test construite par create_all et non par les migrations, aucun total renvoyé par l'API, client du frontend qui ne lit que le corps des réponses, aucune base de 200 000 objets hors de tp-db/.
- Fait par Rémy : réponses aux questions de cadrage (détail dans prompts.md), décisions de la section 7 (total dans l'en-tête X-Total-Count, skip et limit conservés avec un numéro de page validé par le frontend, un seul index d'expression, total par une requête COUNT séparée, extensions et index créés dans conftest.py), réponses aux questions ouvertes de la section 9 (phrase entière cherchée comme une seule sous-chaîne, tarif maximum inclusif, US-02 dans le MVP, base de mesure séparée). Les décisions de la section 7 sont les miennes, Claude Code n'a proposé que les options.
- Fait par Claude Code (Opus 5.5) : fiche mise en cohérence avec ces décisions (6.1, 6.2, hors périmètre, taille, MVP), sans toucher à la colonne Décision ni à la section 9.
- Fait par Rémy : raison de la dernière ligne de la section 7 corrigée (un test EXPLAIN dans la base de test vérifie que la requête et conftest.py utilisent la même expression ; l'EXPLAIN refait sur la base migrée lors des mesures couvre la migration), fiche passée à validée. Claude Code a repris cette protection dans la 6.2, avec la précision que le test doit désactiver le Seq Scan sur une petite table.
- Traces (prompts.md, SUIVI.md, journal.md) mises à jour par Claude Code après la validation de la fiche, comme demandé. Aucune commande git lancée.

## 2026-12-11 · Feature recherche : plan

- Fait par Claude Code (Opus 5.5), avec les consignes de .github/agents/planificateur.agent.md et le plan du tableau de bord comme modèle de forme : lecture de la fiche validée et du code concerné, quatre questions posées avant d'écrire, puis docs/features/recherche/plan.md (8 étapes, traçabilité des 19 critères, recette manuelle). Il a relevé seul que le tri par id décroissant casse deux tests existants, ce que la 6.2 de la fiche n'avait pas vu, et qu'un index absent du modèle risquait d'être signalé en trop par alembic check.
- Fait par Rémy : les quatre arbitrages sont les miens. Index déclaré dans le modèle Item et écrit à la main dans la migration (arrêt demandé si alembic check signale une fausse différence). Attentes des deux tests de tri adaptées à l'ordre décroissant. Base gearshare_mesure dans le conteneur db, remplie par un script SQL versionné avec un terme rare et un terme fréquent. Mesures lancées par moi, résultats dans MESURES.md. Décisions de la section 7 de la fiche mises à jour par moi en conséquence.
- Fait par Claude Code (Opus 5.5), après ma relecture : changement d'ordre de GET /items ajouté à la 6.2 de la fiche, médiane de 5 exécutions par requête ajoutée au protocole de mesure (le protocole de tp-db/MESURES.md ne faisait qu'une exécution), mise à jour de README.md et docs/README.md ajoutée à l'étape 8 (backend/README.md ne décrit pas les routes, rien à y changer). Plan laissé au statut brouillon, à valider par moi. Aucune commande git lancée.

## 2026-12-11 · Feature recherche : étape 1

- Fait par Rémy : plan validé.
- Fait par Claude Code (Opus 5.5) : migration 363a6499aed3 écrite à la main (extensions unaccent et pg_trgm, fonction gearshare_normaliser en IMMUTABLE avec le dictionnaire unaccent explicite, index GIN items_recherche_trgm_idx en gin_trgm_ops, downgrade dans l'ordre inverse), index déclaré dans le modèle Item (expression labellisée et postgresql_ops), extensions et fonction créées dans la fixture engine de conftest.py avant create_all, 2 tests dans backend/tests/test_recherche.py (normalisation, index présent dans la base de test).
- Arrêt demandé par le plan : alembic check signalait l'index comme modifié. Fausse différence : PostgreSQL stocke (titre || ' ') || coalesce(...) avec des parenthèses que SQLAlchemy n'écrit pas, et Alembic ne retire pas les parenthèses intérieures avant de comparer. Essai d'alignement autorisé par Rémy (self_group() sur titre || ' ') : sans effet, annulé. Décision de Rémy : exclure ce seul index de la comparaison par un include_object dans backend/alembic/env.py, fichier hors du plan. alembic check reste actif pour tout le reste du schéma. L'index de la migration reste couvert par l'EXPLAIN sur la base migrée (étape 7).
- Écart de Claude Code : un git diff --stat sur backend/alembic/env.py, en lecture seule, malgré la consigne de ne lancer aucune commande git.
- Vérifié par Claude Code (Opus 5.5) : upgrade 3d33d5a80723 -> 363a6499aed3, puis downgrade -1 (dans psql, plus que btree_gist et plpgsql en extensions, ni fonction ni index de recherche, version 3d33d5a80723), puis upgrade head (version 363a6499aed3, index présent, fonction IMMUTABLE). Après l'exclusion ciblée, downgrade -1 et upgrade rejoués, puis alembic check : « No new upgrade operations detected. » Lint : « All checks passed! » Suite complète : 218 tests verts (216 avant, plus les 2 nouveaux).

## 2026-12-11 · Feature recherche : étape 2

- Fait par Claude Code (Opus 5.5) : 10 tests ajoutés à backend/tests/test_recherche.py avant le code, au niveau du service (AC-01.1 à AC-01.5, antislash, phrase entière, objet sans description, test EXPLAIN sur la requête capturée par before_cursor_execute avec SET LOCAL enable_seqscan = off). Avant le code : 7 échecs attendus et 5 réussites, soit les 2 tests de l'étape 1 et 3 comportements que l'ILIKE sur le titre donnait déjà (casse, aucun résultat, phrase entière). Le test EXPLAIN échouait sur « Index Scan using items_pkey ».
- Fait par Claude Code (Opus 5.5) : expression TEXTE_RECHERCHE définie une seule fois dans backend/app/models/item.py, utilisée par l'Index et par le repository. Le repository échappe \, % et _ (ESCAPE '\') et applique gearshare_normaliser au motif. Tri, total et signature du service inchangés.
- Fait par Claude Code (Opus 5.5) : deux mutations temporaires du repository, annulées. Expression sans coalesce : 8 tests échouent, dont les fonctionnels (une description absente rend la concaténation NULL), donc mutation peu probante. Expression équivalente mais différente de l'index (concat) : seul test_recherche_requete_utilise_l_index_trigramme échoue. La première restauration automatique a échoué (dossier de sauvegarde absent), le fichier a été restauré à la main puis relu avec git diff.
- Vérifié par Claude Code (Opus 5.5) : tests/test_recherche.py et tests/test_items.py, 62 passed. Lint : « All checks passed! » Suite complète : 228 passed (218 avant, plus 10). alembic check : « No new upgrade operations detected. » Après les mutations, suite complète rejouée : 228 passed.

## 2026-12-11 · Feature recherche : étape 3

- Fait par Claude Code (Opus 5.5) : tests écrits avant le code. 8 nouveaux tests dans backend/tests/test_recherche.py (AC-02.1 à AC-02.3, AC-03.1, AC-03.2, AC-03.3, AC-03.5 avec skip=180 et un total de 45, test EXPLAIN sur la requête COUNT(*) réellement émise). Helpers de capture et d'EXPLAIN mis en commun. Le test EXPLAIN de l'étape 2 choisit maintenant la requête de la page parmi celles émises. Attentes des deux tests de tri de test_items.py passées à l'ordre décroissant (10 à 1, puis 30 à 11), noms et intention inchangés. Avant le code : 19 échecs, tous pour une raison attendue (14 AttributeError, list() ne renvoie pas encore PageItems, dont les 9 tests de l'étape 2 via le helper ; 2 TypeError, pas de tarif_max ; 1 StopIteration, aucun COUNT émis ; 2 assertions sur l'ancien ordre).
- Fait par Claude Code (Opus 5.5) : fonction _filtres dans backend/app/repositories/item.py, seule source des conditions (texte, disponibilité, tarif_jour <= tarif_max) pour list et pour le nouveau count. count fait un SELECT count(*) FROM items avec ces filtres, sans tri, skip, limit ni selectinload. list trie par id décroissant. ItemService.list reçoit tarif_max et renvoie PageItems(items, total). Le router renvoie page.items, le contrat de GET /items ne change pas encore. Premier essai avec _filtres en méthode de la classe : ImportError à la collecte, car dans le corps de la classe, list désigne la méthode ItemRepository.list et non le type. Fonction sortie au niveau du module.
- Fait par Claude Code (Opus 5.5) : trois mutations du repository, avec une copie du fichier dans le scratchpad avant, restaurée après chacune. Total sans le tarif maximum : AC-02.2 et AC-02.3 échouent. Tri croissant : AC-03.2 et les deux tests de tri de test_items.py échouent. Tarif strictement inférieur : seul AC-02.2 échoue. Après restauration, fichier identique à la copie (cmp) et aucune trace des mutations dans git diff.
- Vérifié par Claude Code (Opus 5.5) : tests/test_recherche.py et tests/test_items.py, 70 passed. Lint : « All checks passed! » Suite complète : 236 passed (228 avant, plus 8). alembic check : « No new upgrade operations detected. » Suite complète rejouée après les mutations : 236 passed.

## 2026-12-19 · Feature recherche : étape 4

- Fait par Claude Code (Opus 5.5) : tests écrits avant le code. Nouveau fichier backend/tests/test_recherche_api.py (AC-01.6, AC-01.7 avec q vide et q fait d'espaces, AC-01.8 et la longueur comptée après retrait des espaces, AC-01.9 à 100 et 101 caractères, AC-02.4 paramétré sur 0, -1 et abc, AC-03.1 et AC-03.5 sur l'en-tête), et test_openapi_documente_l_en_tete_x_total_count dans backend/tests/test_openapi.py. Avant le code : 12 échecs, tous pour une raison attendue (en-tête X-Total-Count absent, 200 au lieu de 422, q fait d'espaces cherché tel quel, en-tête non déclaré dans l'OpenAPI), et 20 réussites (tests OpenAPI existants).
- Fait par Claude Code (Opus 5.5) : modèle ItemsQuery dans backend/app/schemas/item.py (skip et limit avec leurs bornes et messages actuels, q nettoyé des espaces puis 3 à 100 caractères, tarif_max validé en mode="before" avec le même message pour une valeur non numérique, nulle, négative ou non finie). Le router lit ItemsQuery par Query(), écrit X-Total-Count et le déclare pour la réponse 200. Messages : « La recherche doit contenir au moins 3 caractères. », « La recherche doit contenir au plus 100 caractères. », « Le tarif maximum doit être un nombre strictement positif. ». Pydantic les préfixe de « Value error, », que le frontend retire déjà. test_lister_items_avec_parametres_invalides_renvoie_422 passe sans modification (git diff vide sur test_items.py).
- Décision de Rémy : skip et limit gardent les messages de Pydantic, en anglais. Le frontend les calcule lui-même, un utilisateur ne peut pas les voir, et la fiche ne vise que q, tarif_max et la page.
- Fait par Claude Code (Opus 5.5) : trois mutations, avec une copie du schéma et du router dans le scratchpad avant, restaurée après chacune. strip() retiré : AC-01.7 (espaces) et AC-01.8 (longueur après retrait) échouent. tarif < 0 au lieu de <= 0 : seul AC-02.4[0] échoue. En-tête non écrit : AC-01.6, AC-01.7 (2 cas), AC-03.1 et AC-03.5 échouent. Après restauration, fichiers identiques aux copies (cmp) et aucune trace des mutations dans git diff.
- Vérifié par Claude Code (Opus 5.5) : tests/test_recherche_api.py, tests/test_openapi.py et tests/test_items.py, 82 passed. Lint : « All checks passed! » Suite complète : 248 passed (236 avant, plus 12). alembic check : « No new upgrade operations detected. »

## 2026-12-19 · Feature recherche : étape 5

- Fait par Claude Code (Opus 5.5) : ApiClient découpé en _request (renvoie la réponse httpx ou lève ApiError) et _send (renvoie le JSON). list_items(q, disponible, tarif_max, skip, limit) renvoie (objets, total) lu dans X-Total-Count. La case décochée n'envoie rien, surtout pas disponible=false. Le tarif est transmis brut à l'API.
- Fait par Claude Code (Opus 5.5) : route GET /items du frontend avec q, disponible, tarif_max et page en chaînes. Page absente : 1. Page non entière ou inférieure à 1 : message « Le numéro de page doit être un entier supérieur ou égal à 1. » et statut 422, sans appel à l'API. Sinon skip = (page - 1) × 20 et limit = 20. Une 422 de l'API réaffiche la page avec exc.messages(), le formulaire rempli et le statut 422. Les autres erreurs restent au gestionnaire global.
- Fait par Claude Code (Opus 5.5) : gabarit items/list.html (titre « Objets », formulaire GET prérempli, total et « page X sur Y », liens précédent et suivant construits par urlencode à partir des critères, « Aucun objet ne correspond à la recherche. » ou « Aucun objet pour le moment. » selon qu'un critère est saisi). Cas limites demandés par Rémy : le nombre de pages vaut au moins 1, jamais « page 1 sur 0 », et le lien « Revenir à la première page » n'apparaît que si la page demandée dépasse la dernière.
- Trouvé par Claude Code (Opus 5.5), non corrigé car hors de l'étape 5 : page=99999999999999999999 donne une erreur 500. Le skip calculé dépasse un bigint, et PostgreSQL lève NumericValueOutOfRange. Le défaut est dans l'API, qui n'a jamais borné skip : GET /items?skip=99999999999999999999 donne 500 directement. Décision laissée à Rémy.
- Vérifié par Claude Code (Opus 5.5), par curl sur le frontend en marche, sans redémarrer les conteneurs (rechargement automatique) : page sans critère 200 (« 8 objets · page 1 sur 1 »), q=velo 200 (3 vélos), q=ve 422 (« q : La recherche doit contenir au moins 3 caractères. », value="ve" conservé), tarif_max=abc avec q=velo et disponible=true 422 (message « strictement positif », velo, case cochée et abc conservés), page=0 et page=abc 422 (message du numéro de page), page=999 200 (« 8 objets · page 999 sur 1 » et lien vers /items?page=1), q=xyzxyz 200 (« 0 objet · page 1 sur 1 », « Aucun objet ne correspond à la recherche. »), q=<script>alert(1)</script> affiché échappé (&lt;script&gt;, aucune balise brute), lien de retour qui garde q, disponible et tarif_max. Lint : « All checks passed! » Suite backend : 248 passed.

## 2026-12-19 · Correctif : skip au-delà de la limite de PostgreSQL

- Défaut antérieur à la feature recherche : skip n'a jamais eu de borne haute dans GET /items. Au-delà de 2**63 - 1, PostgreSQL refusait l'OFFSET (NumericValueOutOfRange, bigint out of range) et l'API répondait 500. Trouvé par Claude Code (Opus 5.5) pendant la vérification de l'étape 5, par page=99999999999999999999 sur le frontend, puis reproduit directement sur l'API. La correction, séparée de l'étape 5, est la décision de Rémy.
- Fait par Claude Code (Opus 5.5) : test test_lister_items_avec_skip_au_dela_de_la_limite_postgresql_renvoie_422 dans backend/tests/test_items.py, écrit avant le code (2**63 refusé en 422 sur skip, 2**63 - 1 accepté avec une liste vide et X-Total-Count: 0). Avant le correctif, il échouait sur DataError bigint out of range. Constante SKIP_MAX = 2**63 - 1 dans backend/app/schemas/item.py, utilisée comme borne le de skip dans ItemsQuery (message de Pydantic, comme les autres bornes de skip). Dans frontend/app/routers/items.py, constante SKIP_MAX avec un commentaire qui renvoie à celle du backend, et skip = min((page - 1) × 20, SKIP_MAX) : une page aussi lointaine s'affiche comme une page au-delà de la dernière, sans nouveau message.
- Vérifié par Claude Code (Opus 5.5), par curl, sans redémarrer les conteneurs : frontend page=99999999999999999999 200 (« 8 objets · page 99999999999999999999 sur 1 » et lien vers /items?page=1), avec q=velo 200 (« 3 objets » et lien qui garde q). API skip=99999999999999999999 422 (loc query, skip, « Input should be less than or equal to 9223372036854775807 »), skip=9223372036854775807 200, [] et x-total-count: 8. Lint : « All checks passed! » Suite complète : 249 passed (248 avant, plus 1).

## 2026-12-19 · Correctif : virgule dans le tarif maximum

- Défaut trouvé par Rémy à la relecture de l'étape 5, faite avec l'aide de Claude (chat) : sur un clavier français, le champ tarif propose la virgule, et « 7,5 » était refusé (422, « Le tarif maximum doit être un nombre strictement positif. ») alors que c'est un nombre en français. Correction décidée par Rémy, séparée de l'étape 6, dans le frontend seulement.
- Fait par Claude Code (Opus 5.5) : dans frontend/app/routers/items.py, la virgule est remplacée par un point au seul moment de l'appel à l'API. La saisie gardée pour le formulaire et les liens reste celle que l'utilisateur a tapée. L'API et sa validation sont inchangées.
- Vérifié par Claude Code (Opus 5.5), par curl sur le frontend, sans redémarrer les conteneurs : avant le correctif, tarif_max=7,5 donnait 422. Après : tarif_max=7,5 200 et « 4 objets », les mêmes 4 objets que tarif_max=7.5, avec value="7,5" réaffiché ; tarif_max=abc 422 avec le message de la fiche ; avec q=velo, disponible=true et page=2, le lien de retour garde la saisie (tarif_max=7%2C5). Avec 8 objets dans la base de dev, seul le lien de retour a pu être observé, les liens précédent et suivant étant construits par la même fonction. Lint : « All checks passed! »

## 2026-12-19 · Feature recherche : étape 6

- Fait par Claude Code (Opus 5.5) : base gearshare_mesure créée dans le conteneur db (CREATE DATABASE lancé depuis la base postgres, pour ne pas se connecter à gearshare), puis migrée par le service migrate jusqu'à 363a6499aed3 (index items_recherche_trgm_idx présent). Utilisateur et mot de passe réels pris dans .env sans être affichés : psql passe par "$POSTGRES_USER" dans le conteneur db, et l'URL de migrate est dérivée de DATABASE_URL en ne changeant que le nom de la base.
- Fait par Claude Code (Opus 5.5) : db/mesure/remplir.sql. Garde qui refuse toute autre base que gearshare_mesure (essayée sur la base postgres : erreur, code de sortie 3), TRUNCATE pour pouvoir le relancer, 5 propriétaires, 200 000 objets par generate_series avec 12 titres accentués, « théodolite » dans 5 titres, « bon état » dans la description de 95 % des objets, aucune description pour 5 000 objets, tarifs de 1,00 € à 49,99 €, deux tiers disponibles, puis ANALYZE.
- Fait par Claude Code (Opus 5.5) : db/mesure/requetes.sql. Page et total pour « theodolite » et « etat », copiés du SQL émis par ItemService.list avec SQL_ECHO=true sur gearshare_mesure, paramètres remplacés par des valeurs littérales, casts compris. Mesure « avant » dans BEGIN, DROP INDEX, ROLLBACK. Chaque requête est lancée 5 fois (EXPLAIN ANALYZE puis 4 \g). Le SELECT sur users du selectinload n'est pas mesuré. Le fichier ne contient aucun résultat : les mesures sont faites par Rémy à l'étape 7.
- Vérifié par Claude Code (Opus 5.5) : 200 000 objets, 5 utilisateurs, 5 objets contenant « theodolite » et 190 000 contenant « bon etat » (95,0 %, comptés avec gearshare_normaliser), 190 000 aussi pour « etat ». Remplissage en 2,6 s. Requêtes de requetes.sql lancées une fois sans EXPLAIN, sur une copie du fichier dans le scratchpad : mêmes résultats que le repository (5 lignes et 5 pour theodolite, 20 lignes et 190 000 pour etat), avant et après l'index, code de sortie 0, index toujours présent après le ROLLBACK. Aucun plan ni temps produits. tp-db/, gearshare et gearshare_test non touchés.

## 2026-12-19 · Feature recherche : étape 7

- Fait par Rémy : mesures lancées dans psql le 19/12 sur gearshare_mesure, avec db/mesure/requetes.sql (5 exécutions par requête, médiane des « Execution Time »). docs/features/recherche/MESURES.md mis en forme avec l'aide de Claude (chat).
- Résultats (MESURES.md) : pour « theodolite », Parallel Seq Scan remplacé par un Bitmap Index Scan sur items_recherche_trgm_idx, page de 84.652 ms à 0.035 ms (environ 2 400 fois plus rapide) et total de 84.668 ms à 0.029 ms (environ 2 900 fois). Pour « etat », aucun gain : la page passe par la clé primaire à l'envers avec ou sans index (0.037 ms et 0.039 ms), et le total reste vers 88 ms (87.139 ms et 88.605 ms), car 95 % des lignes doivent être relues. Limite connue : sur un terme fréquent, le total relit presque toute la table, sans conséquence à l'échelle de GearShare.

## 2026-12-19 · Feature recherche : étape 8

- Fait par Claude Code (Opus 5.5) : README.md (ligne « 04 · Recherche et filtres des objets » dans le tableau des fonctionnalités ajoutées, ligne db/mesure/ dans l'organisation du dépôt, État final passé de 216 à 249 tests), docs/README.md (ligne features/recherche/), SUIVI.md (feature recherche : implémentation terminée, recette en cours ; décisions des étapes 1, 4 et 5, des deux correctifs et des mesures ; limite du total sur un terme fréquent en question ouverte). backend/README.md inchangé, comme prévu par le plan. Recette manuelle laissée à Rémy.
- Fait par Claude Code (Opus 5.5) : contrôle de traçabilité. Les 19 critères de la fiche (AC-01.1 à AC-03.6) sont dans la section 4 du plan. Les 29 noms de tests cités par cette section existent dans backend/tests, contrôlés un par un. AC-03.4 et AC-03.6 n'ont pas de test automatisé, comme prévu, et sont couverts par les points 6 et 7 de la recette manuelle. Aucun test test_recherche_ac_ hors du plan.
- Vérifié par Claude Code (Opus 5.5), sans redémarrer les conteneurs : suite complète 249 passed, couverture 98 % (TOTAL 918 instructions, 21 non couvertes). Lint (ruff 0.17.3 sur backend et frontend) : « All checks passed! » alembic check : « No new upgrade operations detected. »
- Vérifié par Rémy : recette manuelle dans le navigateur, étapes 2 à 7 de la section 6 du plan, en navigation privée sur http://localhost:8080/items, avec 32 objets dans la base de dev. Tout est conforme.

## 2026-12-20 · Feature recherche : correctifs de revue

- Défauts trouvés par le relecteur (Claude Code, conversation neuve). Défaut 2 (tarif_max) vérifié par Rémy avec l'aide de Claude (chat) : à moitié faux. tarif_max=1000000 et tarif_max=4.995 se comportaient déjà correctement, seul un nombre démesuré comme 1e200000 donnait une 500. Défaut 3 (absence de tests frontend) refusé par Rémy : le dépôt n'a aucun test frontend, et la recette manuelle couvre AC-03.4 et AC-03.6.
- Fait par Claude Code (Opus 5.5) : défauts reproduits par curl avant le code (API q=abc%00def 500, tarif_max=1e200000 500 ; frontend page=2_0, page=+2 et page=２ en pleine chasse 200). 4 tests ajoutés à backend/tests/test_recherche_api.py avant le code : test_recherche_caractere_nul_dans_q_refuse_en_422, test_recherche_tarif_maximum_au_dela_de_la_colonne_accepte (1000000), test_recherche_tarif_maximum_a_trois_decimales_reste_inclusif_au_centime_pres (4.995 n'inclut pas un objet à 5 €), test_recherche_tarif_maximum_demesure_ne_provoque_pas_de_500 (1e200000). Avant le correctif : 2 échecs pour la bonne raison (DataError « PostgreSQL text fields cannot contain NUL (0x00) bytes », NumericValueOutOfRange « value overflows numeric format »), et les 2 tests qui devaient déjà passer passaient.
- Fait par Claude Code (Opus 5.5) : dans backend/app/schemas/item.py, q contenant \x00 refusé par « La recherche ne doit pas contenir de caractère nul. » (constante MESSAGE_RECHERCHE_CARACTERE_NUL), et tarif_max ramené à TARIF_JOUR_MAX = Decimal("999999.99"), maximum de la colonne Numeric(8, 2), sans nouveau message. Dans frontend/app/routers/items.py, _lire_page n'accepte que des chiffres ASCII (isascii et isdigit). Plan : section 5 (le downgrade supprime unaccent et pg_trgm même s'ils existaient avant, migration non modifiée) et fichiers de l'étape 1 (backend/alembic/env.py). SUIVI.md et README.md (253 tests) mis à jour.
- Vérifié par Claude Code (Opus 5.5), sans redémarrer les conteneurs : les 4 nouveaux tests passent. API par curl : q=abc%00def 422 (loc query, q, « Value error, La recherche ne doit pas contenir de caractère nul. »), tarif_max=1e200000 200 et x-total-count: 32. Frontend par curl : page=2_0 422 et page=2 200 (« 32 objets · page 2 sur 2 »), page=+2 et page=２ 422, tous avec « Le numéro de page doit être un entier supérieur ou égal à 1. » Lint : « All checks passed! » Suite complète : 253 passed (249 avant, plus 4).
- Défaut trouvé par Rémy à la relecture du correctif, avec l'aide de Claude (chat) : tarif_max=1e-200000 donnait encore une 500, un nombre minuscule faisant déborder le numeric de PostgreSQL. Fait par Claude Code (Opus 5.5) : 500 reproduite par curl, tests écrits avant le code (test_recherche_tarif_maximum_minuscule_ne_provoque_pas_de_500 échouait sur NumericValueOutOfRange, test_recherche_tarif_maximum_arrondi_au_centime_inferieur_garde_l_objet_au_centime passait déjà), puis tarif_max arrondi au centime inférieur après le plafond (quantize à CENTIME = Decimal("0.01"), ROUND_FLOOR). Vérifié par Claude Code (Opus 5.5) : les 3 tests (1e-200000, 4.999 avec un objet à 4.99, 4.995 existant) passent. Par curl, tarif_max=1e-200000 et tarif_max=0.001 donnent 200, [] et x-total-count: 0. Lint : « All checks passed! » Suite complète : 255 passed (253 avant, plus 2).

## 2026-12-20 · Feature recherche : correctifs de la revue Copilot

- Défauts trouvés par la revue Copilot de la PR #11 (niveau Lite). Défaut 1 : include_object de backend/alembic/env.py excluait items_recherche_trgm_idx de la comparaison dans tous les cas, donc un index manquant ou en trop n'était plus signalé par alembic check. Défaut 2 : une page de plusieurs milliers de chiffres donnait une 500 sur le frontend, car int() refuse une chaîne de plus de 4 300 chiffres. Ce second défaut a été introduit par le correctif de revue sur le numéro de page (try/except retiré au profit de isascii et isdigit). Corrections décidées par Rémy.
- Fait par Claude Code (Opus 5.5) : include_object n'exclut plus l'index que si compare_to n'est pas None, c'est-à-dire s'il existe à la fois dans le modèle et dans la base. Dans frontend/app/routers/items.py, constante PAGE_CHIFFRES_MAX = 100 : au-delà, message « Le numéro de page est trop grand. » (MESSAGE_PAGE_TROP_GRANDE) et statut 422, sans appel à l'API. _lire_page lève ValueError avec le message à afficher au lieu de renvoyer None.
- Trouvé par Claude Code (Opus 5.5) : le service migrate ne monte que backend/alembic, pas backend/app. alembic check lancé par ce service compare la base aux modèles figés dans l'image au moment du build (pas de table avis, pas d'index dans le modèle) et signale de fausses différences. Les vérifications ci-dessous passent donc par le service backend, qui monte le code actuel, avec DATABASE_URL dérivé de .env en ne changeant que le nom de la base.
- Vérifié par Claude Code (Opus 5.5) sur gearshare_mesure : index supprimé (DROP INDEX), alembic check en échec avec add_index items_recherche_trgm_idx (code de sortie 255). Contre-épreuve avec l'ancien include_object, sur une copie restaurée ensuite (cmp) : « No new upgrade operations detected. », l'index manquant passait inaperçu. Index recréé avec le SQL exact de la migration 363a6499aed3, puis alembic check : « No new upgrade operations detected. » Même résultat sur gearshare.
- Vérifié par Claude Code (Opus 5.5), par curl sur le frontend, sans redémarrer les conteneurs : avant le correctif, page de 5 000 chiffres 500. Après : 5 000 chiffres et 101 chiffres 422 avec « Le numéro de page est trop grand. » (avec q=velo, value="velo" conservé), et aucune requête GET /items dans les logs du backend ; 100 chiffres et 20 chiffres 200 (« 32 objets · page … sur 2 » et lien vers /items?page=1) ; page=2 200 (« 32 objets · page 2 sur 2 ») et une requête GET /items dans les logs ; page=0, page=abc et page=2_0 toujours 422 avec « Le numéro de page doit être un entier supérieur ou égal à 1. » Lint : « All checks passed! » Suite complète : 255 passed.

## 2026-12-20 · Finitions avant le rendu

- Fait par Rémy : PR #11 fusionnée après la revue Copilot. Lancement vérifié sur un clone neuf
  (git clone, cp .env.example .env, docker compose up --build) : migrations appliquées, page
  Objets affichée sur une base vide. Tour complet du site dans le navigateur avec deux comptes
  (recherche, filtres, pagination, demande de prêt, chevauchement refusé, acceptation, refus,
  clôture, avis, tableau de bord, droits).
- Fait par Rémy : retour d'expérience et SUIVI mis à jour (PR #12), README réorganisé pour le
  rendu (PR #13). Audit du dépôt avec l'aide de Claude (chat), puis ces finitions : tarifs
  affichés avec deux décimales, liens de pagination sortis du style du menu, `.ruff_cache/`
  ignoré, feature 01 signalée comme antérieure au flow de la séance 6 dans le README.
