# Plan d'implémentation — Recherche et filtres des objets

**Fiche** : [fiche.md](./fiche.md)

**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes : US-01, US-02 et US-03 (tout le MVP de la fiche).
- MVP : rechercher une phrase dans le titre et la description des objets, sans tenir compte des
  accents ni de la casse, avec un index trigramme. Filtrer par disponibilité et par tarif maximum
  inclusif. Trier par `id` décroissant, renvoyer le total dans `X-Total-Count`. Côté frontend :
  formulaire, critères dans l'URL et pagination par numéro de page. Mesurer le gain sur environ
  200 000 objets.
- Hors plan : recherche mot par mot, disponibilité sur des dates, catégories, recherche floue,
  autocomplétion, tri au choix, taille de page au choix, recherche par propriétaire.

Une étape correspond à un commit cohérent, testable et relisible seul, qui laisse l'application
dans un état qui marche. Les tests backend sont lancés depuis le conteneur, avec des chemins
`tests/...`.

## 2. Décisions retenues

Décisions de la section 7 de la fiche :

- Le total des résultats passe dans l'en-tête `X-Total-Count`, déclaré dans l'OpenAPI de
  `GET /items`. Le corps reste une liste.
- `skip` et `limit` sont conservés. L'API n'a aucune notion de page. Le frontend valide le numéro
  de page et le convertit en `skip = (page - 1) × 20`, `limit = 20`.
- Un seul index GIN trigramme, un index d'expression sur
  `gearshare_normaliser(titre || ' ' || coalesce(description, ''))`.
- Le total est calculé par une requête `COUNT(*)` séparée, avec les mêmes filtres que la page.

Décisions prises en écrivant le plan, après les questions posées à Rémy le 2026-12-11 :

- **L'index est déclaré dans le modèle `Item`** (`Index` dans `__table_args__`) et écrit à la main
  dans la migration, comme la contrainte `EXCLUDE` de `Reservation`. `create_all` le crée donc dans
  la base de test, et `conftest.py` ne crée que les extensions et la fonction, avant `create_all`.
  La dernière décision de la section 7 de la fiche a été mise à jour par Rémy en ce sens. **Si
  `alembic check` signale une fausse différence sur l'expression de l'index, l'agent s'arrête et
  demande à Rémy.**
- Les deux tests existants qui supposent l'ordre croissant gardent leur nom et leur intention, et
  leurs attentes passent à l'ordre décroissant :
  `test_lister_avec_skip_et_limit_renvoie_la_bonne_tranche` et
  `test_lister_sans_limit_renvoie_20_items_au_plus`. C'est une rupture de contrat sur l'ordre de
  `GET /items`, reprise dans la 6.2 et la section 7 de la fiche.
- La base de mesure s'appelle `gearshare_mesure`. Elle vit dans le conteneur `db` existant, elle
  est créée par `psql`, et le service `migrate` y applique les migrations. Un script SQL versionné,
  `db/mesure/remplir.sql`, la remplit avec `generate_series`, comme au TP de la séance 3.
- Les mesures sont lancées par Rémy dans `psql`, et il en note les résultats dans
  `docs/features/recherche/MESURES.md`. Le plan fixe le protocole, et l'agent écrit les requêtes
  exactes dans `db/mesure/requetes.sql`.

Décisions techniques :

- Fonction de normalisation `gearshare_normaliser(text)`, en SQL, `IMMUTABLE`, `PARALLEL SAFE` :
  `lower(public.unaccent('public.unaccent'::regdictionary, $1))`. Le dictionnaire est donné
  explicitement, et c'est ce qui rend la fonction réellement immuable.
- La requête applique la même fonction des deux côtés :
  `gearshare_normaliser(titre || ' ' || coalesce(description, '')) LIKE gearshare_normaliser(:motif) ESCAPE '\'`.
  Le motif vaut `%` + texte échappé + `%`. Le repository échappe `\`, puis `%` et `_`, avec un
  antislash. La concaténation crée un cas limite assumé : une phrase à cheval entre la fin du titre
  et le début de la description est trouvée.
- Le repository construit les filtres une seule fois, dans une méthode privée, et les partage
  entre `list` (page, `ORDER BY id DESC`, `OFFSET`, `LIMIT`) et `count` (`COUNT(*)` sans tri ni
  pagination).
- `ItemService.list` renvoie une dataclass `PageItems(items, total)`. Le router renvoie
  `page.items` et place `page.total` dans l'en-tête.
- Les paramètres de `GET /items` sont validés par un modèle Pydantic de paramètres de requête,
  `ItemsQuery`, dans `backend/app/schemas/item.py` (paramètres de requête en modèle, disponibles
  depuis FastAPI 0.115) :
  - `q` : les espaces de début et de fin sont retirés. Un texte vide devient `None`. Sinon, il
    faut 3 à 100 caractères, avec un message en français levé par un `ValueError`.
  - `tarif_max` : `Decimal` strictement positif. Le validateur `mode="before"` renvoie le même
    message en français pour une valeur non numérique, nulle ou négative.
  - `skip` et `limit` gardent leurs bornes et leurs messages actuels.
  - Les paramètres inconnus restent ignorés (pas de `extra="forbid"`).
- `ApiClient` du frontend : `_send` est découpé en `_request`, qui renvoie la réponse `httpx`, et
  `_send`, qui l'appelle et renvoie le JSON. `list_items` utilise `_request` et renvoie
  `(objets, total)`.
- Dans le frontend, la route `GET /items` reçoit `q`, `disponible`, `tarif_max` et `page` en
  chaînes optionnelles. Sinon, FastAPI rejetterait lui-même une valeur non numérique avant le
  message prévu par AC-02.4 et AC-03.6. Le tarif est transmis brut à l'API, qui le valide. La
  page est validée par le frontend. La case « disponibles seulement » décochée n'envoie rien, et
  surtout pas `disponible=false`.
- Une erreur de l'API (422) ou un numéro de page invalide réaffiche la page Objets avec les
  messages, le formulaire rempli et le statut 422, sur le modèle de `create_item`. Le `401` et les
  autres erreurs restent au gestionnaire global de `frontend/app/main.py`.
- Le frontend n'a aucun test automatisé dans le dépôt. Les libellés, les liens, l'URL et les
  messages sont vérifiés dans la recette manuelle, pas par de faux tests backend.

## 3. Étapes

### Étape 1 — Extensions, fonction, index et base de test

- **Objectif** : créer en base tout ce dont la recherche a besoin, dans la base migrée comme dans
  la base de test, sans encore changer le comportement de l'API.
- **Fichiers touchés** :
  - `backend/alembic/versions/<révision>_recherche_trigramme.py` (nouveau, écrit à la main)
  - `backend/app/models/item.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_recherche.py` (nouveau)
  - `backend/alembic/env.py`, ajouté pendant l'étape sur décision de Rémy : `alembic check`
    signalait une fausse différence sur l'expression de l'index (parenthèses ajoutées par
    PostgreSQL). Un `include_object` exclut ce seul index de la comparaison (voir le journal).
- **Changements** :
  - Migration `upgrade` : `CREATE EXTENSION IF NOT EXISTS unaccent`, puis `pg_trgm`,
    `CREATE OR REPLACE FUNCTION gearshare_normaliser(text)`, et
    `CREATE INDEX items_recherche_trgm_idx ON items USING gin (gearshare_normaliser(titre || ' ' || coalesce(description, '')) gin_trgm_ops)`.
  - Migration `downgrade` : suppression de l'index, de la fonction, puis des deux extensions, dans
    l'ordre inverse.
  - Déclarer le même index dans `Item.__table_args__` (GIN, `gin_trgm_ops`, même expression). La
    forme exacte de la déclaration SQLAlchemy est choisie à l'implémentation. Le critère est
    qu'`alembic check` ne signale aucune différence.
  - Dans la fixture `engine`, créer `unaccent`, `pg_trgm` et la fonction à côté de `btree_gist`,
    avant `create_all`. L'index vient de `create_all`.
- **Tests à écrire** dans `backend/tests/test_recherche.py` :
  - `test_recherche_normalisation_retire_accents_et_casse` : `gearshare_normaliser('Vélo De Ville')`
    vaut `'velo de ville'` dans la base de test.
  - `test_recherche_index_trigramme_existe_dans_la_base_de_test` : `pg_indexes` contient
    `items_recherche_trgm_idx`, ce qui prouve que `create_all` a pu le créer après la fonction.
- **Critères d'acceptation couverts** : aucun directement. C'est le prérequis d'AC-01.1 et
  d'AC-01.2.
- **Arrêt** : si `alembic check` signale une différence sur l'expression de l'index alors que la
  migration et le modèle sont équivalents, ne pas contourner : s'arrêter et demander à Rémy.
- **À savoir expliquer** :
  - pourquoi `unaccent()` seul n'est pas `IMMUTABLE`, et pourquoi la fonction enveloppe l'est ;
  - pourquoi la fonction doit exister avant `create_all` dans la base de test ;
  - pourquoi l'index est à la fois dans le modèle et dans une migration écrite à la main ;
  - ce que fait `gin_trgm_ops`.
- **Vérification** : Rémy relit la migration avant de l'appliquer.

  ```bash
  docker compose run --rm migrate
  docker compose run --rm backend alembic downgrade -1
  docker compose run --rm backend alembic upgrade head
  docker compose run --rm backend alembic check
  docker compose run --rm backend pytest
  ```

### Étape 2 — Recherche texte dans le repository

- **Objectif** : chercher une phrase dans le titre et la description, sans tenir compte des
  accents ni de la casse, avec `%` et `_` pris au pied de la lettre, en passant par l'index.
- **Fichiers touchés** :
  - `backend/app/repositories/item.py`
  - `backend/tests/test_recherche.py`
- **Changements** :
  - Remplacer `Item.titre.ilike(f"%{q}%")` par la condition normalisée et échappée décrite en
    section 2, dans la méthode privée de filtres.
  - Ne rien changer encore au tri, au total ni à la signature du service.
- **Tests à écrire**, au niveau du service (`ItemService.list`) :
  - `test_recherche_ac_01_1_velo_trouve_velo_de_ville` : « velo » trouve « Vélo de ville ».
  - `test_recherche_ac_01_2_majuscules_ignorees` : « PERCEUSE » trouve « Perceuse ».
  - `test_recherche_ac_01_3_mot_dans_la_description` : « perceuse » trouve l'objet « Outil » décrit
    comme « visseuse-perceuse 18V ».
  - `test_recherche_ac_01_4_aucun_objet_ne_correspond` : aucun résultat, et les objets sans le mot
    n'apparaissent pas.
  - `test_recherche_ac_01_5_pourcent_cherche_tel_quel` : « 100% » trouve « Lot 100% neuf » mais
    pas « Lot 1000 neuf ».
  - `test_recherche_ac_01_5_souligne_cherche_tel_quel` : « a_b » ne trouve pas « axb ».
  - `test_recherche_antislash_cherche_tel_quel` : un antislash dans le texte ne casse pas
    l'échappement.
  - `test_recherche_phrase_entiere_cherchee_comme_une_sous_chaine` : « perceuse bosch » trouve
    « Perceuse Bosch 18V », mais pas « Bosch perceuse ».
  - `test_recherche_objet_sans_description_trouve_par_son_titre` : `coalesce` ne fait pas
    disparaître un objet dont la description est absente.
  - `test_recherche_requete_utilise_l_index_trigramme` : capture la requête réellement exécutée
    (événement `before_cursor_execute`, comme `test_stats_ac_01_1_une_seule_requete_sql`), puis
    lance `SET LOCAL enable_seqscan = off` et `EXPLAIN` sur cette requête, et vérifie que le plan
    nomme `items_recherche_trgm_idx`. Ce test prouve que la requête et la base de test utilisent la
    même expression, pas que la base de test et la migration sont identiques.
- **Critères d'acceptation couverts** : AC-01.1 à AC-01.5, côté données.
- **À savoir expliquer** :
  - pourquoi la fonction est appliquée aussi au motif ;
  - pourquoi l'antislash est échappé avant `%` et `_` ;
  - pourquoi un plan sans l'index ne provoque aucune erreur, et comment le test l'attrape ;
  - pourquoi le test désactive le Seq Scan.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_recherche.py tests/test_items.py
  ```

### Étape 3 — Tarif maximum, tri décroissant et total dans le service

- **Objectif** : combiner texte, disponibilité et tarif maximum, trier du plus récent au plus
  ancien, et calculer le total des résultats.
- **Fichiers touchés** :
  - `backend/app/repositories/item.py`
  - `backend/app/services/item.py`
  - `backend/app/routers/items.py` (seulement pour renvoyer `page.items`)
  - `backend/tests/test_recherche.py`
  - `backend/tests/test_items.py`
- **Changements** :
  - Filtre `Item.tarif_jour <= tarif_max` dans la méthode privée de filtres.
  - `ORDER BY Item.id DESC` dans `list`.
  - Nouvelle méthode `count` : `COUNT(*)` avec les mêmes filtres, sans tri ni pagination.
  - `ItemService.list` reçoit `tarif_max` et renvoie `PageItems(items, total)`. Le router renvoie
    `page.items` : le contrat de la réponse ne change pas encore.
  - Adapter les attentes des deux tests existants à l'ordre décroissant (50 à 41, puis 30 à 11).
- **Tests à écrire**, au niveau du service :
  - `test_recherche_ac_02_1_seulement_les_disponibles` : seuls les objets disponibles restent.
  - `test_recherche_ac_02_2_tarif_maximum_inclusif` : à 5 €, les objets à 3 € et 5 € restent,
    l'objet à 8 € disparaît.
  - `test_recherche_ac_02_3_texte_et_filtres_combines` : seul « Vélo de ville » reste parmi les
    trois vélos de la fiche.
  - `test_recherche_ac_03_1_total_independant_de_la_page` : avec 45 objets, la page contient 20
    objets et le total vaut 45.
  - `test_recherche_ac_03_2_plus_recents_d_abord` : identifiants décroissants.
  - `test_recherche_ac_03_3_trois_pages_sans_doublon_ni_oubli` : `skip` 0, 20 et 40 donnent
    ensemble les 45 objets, chacun une seule fois.
  - `test_recherche_ac_03_5_page_au_dela_de_la_derniere` : `skip=180` donne une liste vide et un
    total de 45.
  - `test_recherche_comptage_utilise_l_index_trigramme` : même méthode que le test de l'étape 2,
    sur la requête `COUNT(*)`.
- **Critères d'acceptation couverts** : AC-02.1 à AC-02.3, AC-03.1 à AC-03.3 et AC-03.5, côté
  données.
- **À savoir expliquer** :
  - pourquoi un tri sur l'`id` unique garantit qu'aucun objet ne saute ni ne se répète ;
  - pourquoi deux requêtes, et pourquoi le total ne disparaît pas sur une page vide ;
  - pourquoi les filtres sont construits à un seul endroit ;
  - pourquoi les deux tests existants changent d'attente.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_recherche.py tests/test_items.py
  ```

### Étape 4 — Validation des paramètres et en-tête `X-Total-Count`

- **Objectif** : exposer la recherche par l'API, refuser les paramètres invalides avec des
  messages en français et renvoyer le total dans un en-tête documenté.
- **Fichiers touchés** :
  - `backend/app/schemas/item.py`
  - `backend/app/routers/items.py`
  - `backend/tests/test_recherche_api.py` (nouveau)
  - `backend/tests/test_openapi.py`
- **Changements** :
  - Modèle `ItemsQuery` (section 2) utilisé par `list_items` à la place des paramètres séparés.
  - Le router écrit `X-Total-Count` dans la réponse et déclare l'en-tête (description, entier)
    dans les `responses` de la route pour le code 200.
- **Tests à écrire** dans `backend/tests/test_recherche_api.py` :
  - `test_recherche_ac_01_6_visiteur_obtient_les_memes_resultats` : `raw_client` et
    `client_alice` reçoivent les mêmes objets et le même total pour « velo ».
  - `test_recherche_ac_01_7_texte_vide_ou_espaces_liste_tout` : `q=""` et `q="   "` listent tous
    les objets.
  - `test_recherche_ac_01_8_moins_de_3_caracteres_refuse` : `q="ve"` donne 422, `loc[-1] == "q"`,
    et le message parle de 3 caractères.
  - `test_recherche_ac_01_8_longueur_comptee_apres_retrait_des_espaces` : `q="  ve  "` est
    refusé, `q=" vel "` est accepté.
  - `test_recherche_ac_01_9_plus_de_100_caracteres_refuse` : 101 caractères sont refusés, 100 sont
    acceptés.
  - `test_recherche_ac_02_4_tarif_maximum_invalide_refuse` (paramétré : `0`, `-1`, `abc`) : 422,
    `loc[-1] == "tarif_max"`, et le message dit « strictement positif ».
  - `test_recherche_ac_03_1_total_dans_l_en_tete` : 45 objets donnent 20 objets dans le corps et
    `X-Total-Count: 45`.
  - `test_recherche_ac_03_5_skip_au_dela_renvoie_liste_vide_et_total` : `skip=180` donne 200, `[]`
    et `X-Total-Count: 45`.
  - `test_openapi_documente_l_en_tete_x_total_count` dans `backend/tests/test_openapi.py` : la
    réponse 200 de `GET /items` déclare `X-Total-Count`.
  - Le test existant `test_lister_items_avec_parametres_invalides_renvoie_422` doit passer sans
    modification.
- **Critères d'acceptation couverts** : AC-01.6 à AC-01.9, AC-02.4, et le contrat d'AC-03.1 et
  d'AC-03.5.
- **À savoir expliquer** :
  - comment FastAPI valide un modèle Pydantic de paramètres de requête ;
  - pourquoi le validateur de `tarif_max` est en `mode="before"` ;
  - pourquoi le total est dans un en-tête et pas dans le corps ;
  - pourquoi l'API n'a pas de notion de page.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_recherche_api.py tests/test_openapi.py tests/test_items.py
  ```

### Étape 5 — Page Objets : formulaire, pagination et messages

- **Objectif** : rendre la recherche utilisable dans le navigateur, avec des critères conservés
  dans l'URL.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/list.html`
- **Changements** :
  - `ApiClient` : `_request` et `_send` (section 2). `list_items(*, q, disponible, tarif_max, skip, limit)`
    renvoie `(objets, total)`, le total étant lu dans `X-Total-Count`.
  - Route `GET /items` :
    - lit `q`, `disponible`, `tarif_max` et `page` en chaînes ;
    - une page absente vaut 1 ;
    - une page non entière ou inférieure à 1 donne le message « Le numéro de page doit être un
      entier supérieur ou égal à 1. », sans appel à l'API ;
    - sinon, l'API est appelée avec `skip = (page - 1) × 20` et `limit = 20` ;
    - une 422 de l'API réaffiche la page avec `exc.messages()`, le formulaire rempli et le
      statut 422.
  - Gabarit :
    - titre « Objets » ;
    - formulaire GET avec le texte, la case « disponibles seulement » (décochée par défaut) et le
      tarif maximum, tous préremplis ;
    - le total, « page X sur Y », et des liens précédent et suivant construits avec
      `urlencode` à partir des critères ;
    - « Aucun objet ne correspond à la recherche. » quand le total est nul et qu'un critère est
      saisi, « Aucun objet pour le moment. » sinon ;
    - un lien « Revenir à la première page » quand la page dépasse la dernière.
  - Laisser le `401` et les autres erreurs au gestionnaire global de `frontend/app/main.py`.
- **Tests automatisés** : aucun, faute de tests du frontend dans le dépôt. Vérification par la
  recette manuelle (section 6).
- **Critères d'acceptation couverts** : affichage d'AC-01.4, AC-01.8, AC-01.9, AC-02.4, AC-03.1,
  AC-03.4 à AC-03.6.
- **À savoir expliquer** :
  - pourquoi les paramètres de la route frontend sont des chaînes ;
  - pourquoi une case décochée ne doit pas envoyer `disponible=false` ;
  - comment le nombre de pages se calcule à partir de `X-Total-Count` ;
  - pourquoi le texte réaffiché ne crée pas de faille XSS (échappement de Jinja).
- **Vérification** : `docker compose up --build`, puis les étapes 2 à 7 de la recette manuelle.

### Étape 6 — Base de mesure et requêtes du protocole

- **Objectif** : disposer d'une base séparée d'environ 200 000 objets et des requêtes exactes à
  mesurer, sans toucher à `tp-db/`, `gearshare` ni `gearshare_test`.
- **Fichiers touchés** :
  - `db/mesure/remplir.sql` (nouveau)
  - `db/mesure/requetes.sql` (nouveau)
- **Changements** :
  - `remplir.sql` :
    - crée quelques utilisateurs propriétaires (5) ;
    - insère 200 000 objets avec `generate_series`, des titres et descriptions variés et
      accentués (« Vélo de ville », « Échelle télescopique », « Perceuse à percussion »…), et des
      tarifs et disponibilités variés ;
    - place un terme rare (« théodolite ») dans 5 objets seulement, et un terme fréquent (« bon
      état » dans la description) dans environ 95 % des objets ;
    - termine par `ANALYZE items`.
  - `requetes.sql` :
    - les requêtes de page (`ORDER BY id DESC LIMIT 20`) et de total (`COUNT(*)`), pour
      « theodolite » et pour « etat » (sans accent, pour exercer `unaccent`) ;
    - chaque requête est copiée du SQL réellement émis par le repository (`SQL_ECHO=true`), avec
      les paramètres remplacés par des valeurs littérales ;
    - la mesure « avant l'index » se fait dans une transaction annulée :
      `BEGIN; DROP INDEX items_recherche_trgm_idx; EXPLAIN ANALYZE ...; ROLLBACK;`.
- **Tests automatisés** : aucun. La vérification porte sur le remplissage.
- **À savoir expliquer** :
  - pourquoi un terme rare et un terme fréquent ;
  - pourquoi la mesure « avant » se fait dans une transaction annulée ;
  - pourquoi les requêtes sont copiées du SQL réellement émis ;
  - pourquoi `ANALYZE` après le remplissage.
- **Vérification** :

  ```bash
  docker compose exec db psql -U gearshare -d gearshare -c "CREATE DATABASE gearshare_mesure"
  docker compose run --rm -e DATABASE_URL=postgresql+psycopg://gearshare:gearshare@db:5432/gearshare_mesure migrate
  docker compose exec -T db psql -U gearshare -d gearshare_mesure < db/mesure/remplir.sql
  docker compose exec db psql -U gearshare -d gearshare_mesure -c "SELECT count(*) FROM items"
  ```

### Étape 7 — Mesures (Rémy)

- **Objectif** : vérifier la métrique technique de la fiche sur la base migrée.
- **Fait par** : Rémy, dans `psql`, avec le protocole de `tp-db/MESURES.md`.
- **Fichiers touchés** : `docs/features/recherche/MESURES.md` (nouveau, écrit par Rémy).
- **Protocole** :
  - Pour « theodolite » et « etat », lancer `EXPLAIN ANALYZE` sur la page et sur le total, avant
    l'index (transaction annulée) et après.
  - Lancer chaque requête 5 fois et noter la médiane des 5 temps d'exécution. Le protocole de
    `tp-db/MESURES.md` ne prévoyait qu'une exécution par mesure. Une seule exécution dépend trop
    du cache, la première surtout. Pour les mesures « avant l'index », les 5 exécutions se font
    dans la même transaction annulée.
  - Pour chaque mesure, noter le nœud (Seq Scan, Bitmap Index Scan…), qui doit être le même sur les
    5 exécutions, la médiane du temps d'exécution et le nombre de lignes.
  - Attendu pour « theodolite » : un Bitmap Index Scan sur `items_recherche_trgm_idx` à la place du
    Seq Scan, et un temps nettement plus bas, sur la page comme sur le total.
  - Pour « etat », PostgreSQL peut garder le Seq Scan, ou parcourir la clé primaire à l'envers
    pour la page triée. C'est normal : on le note.
  - Cet `EXPLAIN` sur la base migrée est la vérification qui prouve que la requête utilise l'index
    créé par la migration.
- **Critères d'acceptation couverts** : aucun. C'est la métrique de la section 2 de la fiche.

### Étape 8 — Recette finale

- **Objectif** : contrôler la traçabilité, lancer les vérifications globales et jouer la recette.
- **Fichiers touchés** :
  - `README.md` :
    - une ligne « 04 · Recherche et filtres des objets » dans le tableau des fonctionnalités
      ajoutées, avec ses livrables et `docs/features/recherche/` (fiche, plan, prompts,
      `MESURES.md`) ;
    - une ligne `db/mesure/` dans le tableau « Organisation du dépôt » ;
    - le nombre de tests de la ligne « État final », mis à jour avec le résultat de la suite.
  - `docs/README.md` : une ligne `features/recherche/` (fiche, plan, prompts, `MESURES.md`).
  - `backend/README.md` : rien à changer. Il décrit les couches et les modèles, pas les routes de
    l'API, et la feature n'ajoute ni couche ni modèle.
- **Contrôles** :
  - Chaque critère a un test `test_recherche_ac_...` ou une étape de recette manuelle.
  - Suite complète, lint et recette manuelle.
  - Les READMEs citent les nouveaux fichiers et le nombre de tests réellement obtenu.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest
  docker run --rm -v "$PWD":/src -w /src python:3.12-slim \
    sh -c "pip install -q ruff==0.17.3 && ruff check backend frontend"
  docker compose run --rm backend alembic check
  docker compose up --build
  ```

## 4. Traçabilité critères → tests

| Critère | Test ou vérification | Étape |
|---|---|---|
| AC-01.1 | `test_recherche_ac_01_1_velo_trouve_velo_de_ville`; recette | 2, 8 |
| AC-01.2 | `test_recherche_ac_01_2_majuscules_ignorees`; recette | 2, 8 |
| AC-01.3 | `test_recherche_ac_01_3_mot_dans_la_description` | 2 |
| AC-01.4 | `test_recherche_ac_01_4_aucun_objet_ne_correspond`; recette du message | 2, 5, 8 |
| AC-01.5 | `test_recherche_ac_01_5_pourcent_cherche_tel_quel`; `test_recherche_ac_01_5_souligne_cherche_tel_quel` | 2 |
| AC-01.6 | `test_recherche_ac_01_6_visiteur_obtient_les_memes_resultats`; recette déconnectée | 4, 8 |
| AC-01.7 | `test_recherche_ac_01_7_texte_vide_ou_espaces_liste_tout` | 4 |
| AC-01.8 | `test_recherche_ac_01_8_moins_de_3_caracteres_refuse`; `test_recherche_ac_01_8_longueur_comptee_apres_retrait_des_espaces`; recette du message et de la saisie conservée | 4, 5, 8 |
| AC-01.9 | `test_recherche_ac_01_9_plus_de_100_caracteres_refuse`; recette | 4, 5, 8 |
| AC-02.1 | `test_recherche_ac_02_1_seulement_les_disponibles`; recette de la case | 3, 8 |
| AC-02.2 | `test_recherche_ac_02_2_tarif_maximum_inclusif` | 3 |
| AC-02.3 | `test_recherche_ac_02_3_texte_et_filtres_combines` | 3 |
| AC-02.4 | `test_recherche_ac_02_4_tarif_maximum_invalide_refuse`; recette du message et des critères conservés | 4, 5, 8 |
| AC-03.1 | `test_recherche_ac_03_1_total_independant_de_la_page`; `test_recherche_ac_03_1_total_dans_l_en_tete`; recette du total et de « page X sur Y » | 3, 4, 8 |
| AC-03.2 | `test_recherche_ac_03_2_plus_recents_d_abord` | 3 |
| AC-03.3 | `test_recherche_ac_03_3_trois_pages_sans_doublon_ni_oubli` | 3 |
| AC-03.4 | recette : page suivante, rechargement et lien copié | 5, 8 |
| AC-03.5 | `test_recherche_ac_03_5_page_au_dela_de_la_derniere`; `test_recherche_ac_03_5_skip_au_dela_renvoie_liste_vide_et_total`; recette du lien vers la première page | 3, 4, 8 |
| AC-03.6 | recette : `page=0`, `page=-1`, `page=abc` | 5, 8 |

Tests hors critères : `test_recherche_normalisation_retire_accents_et_casse`,
`test_recherche_index_trigramme_existe_dans_la_base_de_test`,
`test_recherche_antislash_cherche_tel_quel`,
`test_recherche_phrase_entiere_cherchee_comme_une_sous_chaine`,
`test_recherche_objet_sans_description_trouve_par_son_titre`,
`test_recherche_requete_utilise_l_index_trigramme`,
`test_recherche_comptage_utilise_l_index_trigramme`,
`test_openapi_documente_l_en_tete_x_total_count`.

## 5. Migration et retour arrière

- La migration est réversible. `downgrade` supprime l'index, la fonction, puis les extensions
  `pg_trgm` et `unaccent`. Aucune donnée n'est modifiée, ni à la montée ni à la descente : seul
  l'index est construit à partir des lignes existantes.
- Le `downgrade` supprime `unaccent` et `pg_trgm` même si ces extensions existaient avant la
  migration, puisque l'`upgrade` les crée par `IF NOT EXISTS` sans noter si elles étaient déjà
  là. Dans GearShare, aucune autre partie du schéma ne s'en sert. La migration, déjà appliquée,
  n'est pas modifiée.
- Après un `downgrade`, `alembic check` signalera l'index du modèle comme manquant. C'est attendu
  tant que le code de la feature est présent.
- Pour annuler la feature après livraison, revenir sur le code (modèle, repository, service,
  schéma, router, frontend, tests), puis lancer `alembic downgrade` d'une révision. La base
  `gearshare_mesure` peut être supprimée à part, sans effet sur `gearshare` ni `gearshare_test`.
- Le changement d'ordre de `GET /items` (décroissant) et la longueur minimale de `q` sont les
  seules ruptures du contrat. Elles disparaissent avec le retour arrière.

## 6. Recette manuelle

1. Démarrer avec `docker compose up --build`. Créer, avec le compte d'Alice : « Vélo de ville »
   (disponible, 5 €), « Vélo de course » (indisponible), « Vélo électrique » (disponible, 15 €),
   « Outil » décrit comme « visseuse-perceuse 18V », « Lot 100% neuf » et « Lot 1000 neuf ». Pour
   la pagination, créer assez d'objets pour dépasser 20 résultats (au moins 21 objets dont le
   titre contient « Test »).
2. Ouvrir « Objets » sans être connecté : le titre est « Objets », la case « disponibles
   seulement » est décochée, la recherche fonctionne comme avec un compte connecté.
3. Chercher « velo » : les trois vélos. Chercher « perceuse » : « Outil ». Chercher « 100% » :
   seulement « Lot 100% neuf ». Chercher « xyzxyz » : « Aucun objet ne correspond à la
   recherche. »
4. Chercher « ve » puis un texte de 101 caractères : message en français, texte conservé dans le
   champ.
5. Chercher « velo », cocher « disponibles seulement », tarif maximum 10 : seul « Vélo de ville ».
   Saisir les tarifs 0, -1 et `abc` (en modifiant l'URL pour `abc`) : message « strictement
   positif », autres critères conservés.
6. Chercher « test » : total affiché, « page 1 sur 2 », objets les plus récents en premier. Passer
   à la page 2, recharger, copier le lien dans un autre onglet : critères et page conservés, aucun
   objet répété entre les pages.
7. Modifier l'URL : `page=10` donne une liste vide, le total inchangé et le lien « Revenir à la
   première page ». `page=0`, `page=-1` et `page=abc` donnent le message sur le numéro de page.
