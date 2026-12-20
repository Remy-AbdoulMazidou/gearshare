# Fiche feature — Recherche et filtres des objets

**Statut** : validée
**Auteurs** : Rémy, rédigé avec Claude Code (Opus 5.5) à partir des réponses de cadrage
**Date** : 2026-12-11

## 1. Le problème

Un étudiant qui cherche un objet précis, une perceuse par exemple, ne peut pas le trouver
directement. La page Objets n'affiche que les 20 premiers objets. Elle n'a ni champ de recherche,
ni filtre, ni moyen de voir les objets suivants. Dès que le catalogue dépasse 20 objets, une partie
du matériel devient invisible depuis l'écran.

L'API propose déjà une recherche texte, mais elle ne regarde que le titre et tient compte des
accents. Une recherche avec un joker en tête lit aussi toute la table.

Signaux :

- Séance 3 (`tp-db/sql/requetes.sql`, requête 2) : `ILIKE '%velo%'` ne trouve pas « Vélo de
  ville », parce que ILIKE ignore la casse mais pas les accents.
- Séance 3 (`tp-db/MESURES.md`, cas a) : un `LIKE` avec un joker en tête fait un Seq Scan sur
  environ 200 000 objets (11,4 ms), même avec un index B-tree sur le titre.
- La page Objets du frontend demande toujours les 20 premiers objets, sans aucun autre paramètre.

## 2. L'hypothèse et la métrique

> Si nous permettons de chercher un mot dans le titre et la description des objets, sans tenir
> compte des accents ni de la casse, avec des filtres et une pagination, et en nous appuyant sur
> un index adapté aux jokers en tête, alors les étudiants retrouveront l'objet voulu sans
> parcourir la liste, et la recherche restera rapide quand le catalogue grandira.

- **Métrique technique** : `EXPLAIN ANALYZE` sur environ 200 000 objets, avant et après l'index,
  avec le même protocole que `tp-db/MESURES.md` (`ANALYZE items` après la création de l'index).
  - Terme rare : on attend un Bitmap Index Scan à la place du Seq Scan, et un temps nettement plus
    bas.
  - Requête qui compte le total : mesurée elle aussi, car la pagination la lance à chaque page.
  - Terme présent dans presque tous les objets : PostgreSQL peut garder le Seq Scan, et c'est
    normal. On le note sans le considérer comme un échec.
- **Métrique fonctionnelle** : « velo » trouve « Vélo de ville ».

## 3. Les utilisateurs concernés

- **Visiteur non connecté** : parcourir et chercher dans le catalogue avant de créer un compte. La
  liste des objets est publique aujourd'hui, et elle le reste.
- **Emprunteur connecté** : trouver vite un objet précis, disponible, dans son budget, pour le
  réserver.
- **Prêteur** : pas de besoin propre. Ses objets doivent pouvoir être retrouvés par leur titre et
  leur description.

## 4. User stories et critères d'acceptation

Format des stories : *En tant que [rôle], je veux [action] afin de [bénéfice].*
Format des critères : *Given / When / Then*, observables de l'extérieur. **Incluez les cas de
refus** (non connecté, pas le droit, ressource absente, doublon, donnée invalide).

### US-01 — Rechercher un objet par mot-clé

En tant que visiteur ou emprunteur, je veux taper un mot et voir les objets dont le titre ou la
description le contient afin de trouver un objet sans parcourir toute la liste.

```text
AC-01.1  Given un objet intitulé « Vélo de ville » existe
         When  je cherche « velo »
         Then  « Vélo de ville » fait partie des résultats, et la recherche ignore donc les
               accents

AC-01.2  Given un objet intitulé « Perceuse » existe
         When  je cherche « PERCEUSE »
         Then  « Perceuse » fait partie des résultats, et la recherche ignore donc la casse

AC-01.3  Given un objet intitulé « Outil » a la description « visseuse-perceuse 18V » et aucun
               titre ne contient « perceuse »
         When  je cherche « perceuse »
         Then  cet objet fait partie des résultats

AC-01.4  Given des objets dont ni le titre ni la description ne contiennent le mot cherché
         When  je cherche ce mot
         Then  ces objets n'apparaissent pas, et si aucun objet ne correspond, un message indique
               qu'aucun objet ne correspond à la recherche

AC-01.5  Given un objet intitulé « Lot 100% neuf » et un objet intitulé « Lot 1000 neuf »
         When  je cherche « 100% »
         Then  seul « Lot 100% neuf » est trouvé, car les caractères % et _ sont cherchés tels
               quels et pas comme des jokers

AC-01.6  Given je ne suis pas connecté
         When  je cherche « velo »
         Then  j'obtiens les mêmes résultats qu'un utilisateur connecté

AC-01.7  Given des objets existent
         When  je lance une recherche vide, ou faite seulement d'espaces
         Then  aucune recherche texte n'est appliquée et tous les objets sont listés

AC-01.8  Given des objets existent
         When  je cherche un texte de moins de 3 caractères, par exemple « ve »
         Then  la recherche est refusée, un message indique qu'il faut au moins 3 caractères, et
               le texte saisi reste dans le champ

AC-01.9  Given des objets existent
         When  je cherche un texte de plus de 100 caractères
         Then  la recherche est refusée, un message indique la limite de 100 caractères, et le
               texte saisi reste dans le champ
```

### US-02 — Filtrer par disponibilité et par tarif maximum

En tant qu'emprunteur, je veux ne garder que les objets disponibles et ceux dont le tarif ne
dépasse pas mon budget afin de ne voir que les objets que je peux réellement emprunter.

```text
AC-02.1  Given des objets disponibles et des objets indisponibles existent
         When  je demande seulement les objets disponibles
         Then  seuls les objets disponibles sont listés

AC-02.2  Given des objets à 3 €, 5 € et 8 € par jour existent
         When  je fixe un tarif maximum de 5 € par jour
         Then  seuls les objets à 3 € et 5 € sont listés

AC-02.3  Given un objet « Vélo de ville » disponible à 5 €, un objet « Vélo de course »
               indisponible et un objet « Vélo électrique » disponible à 15 €
         When  je cherche « velo » avec seulement les objets disponibles et un tarif maximum de
               10 €
         Then  seul « Vélo de ville » est listé, car le texte et les filtres se combinent

AC-02.4  Given des objets existent
         When  je fixe un tarif maximum nul, négatif ou non numérique
         Then  la recherche est refusée, un message explique que le tarif maximum doit être un
               nombre strictement positif, et les autres critères saisis sont conservés
```

### US-03 — Parcourir les résultats page par page

En tant que visiteur ou emprunteur, je veux parcourir les résultats page par page, en connaissant
leur nombre total, et retrouver ma recherche en rechargeant la page ou en partageant le lien afin
de voir tout le catalogue et d'envoyer une recherche à quelqu'un.

```text
AC-03.1  Given 45 objets correspondent à ma recherche
         When  j'affiche les résultats
         Then  je vois 20 objets par page, le nombre total de résultats (45), le numéro de la page
               courante et le nombre de pages (3)

AC-03.2  Given des objets ont été ajoutés les uns après les autres
         When  j'affiche une page de résultats
         Then  les objets les plus récemment ajoutés apparaissent en premier

AC-03.3  Given 45 objets correspondent à ma recherche
         When  je parcours les pages 1, 2 et 3
         Then  chaque objet apparaît exactement une fois sur l'ensemble des pages, sans doublon
               ni oubli

AC-03.4  Given j'ai cherché « velo » avec seulement les objets disponibles et un tarif maximum
         When  je passe à la page suivante, je recharge la page ou j'ouvre le lien copié
         Then  la recherche, les filtres et le numéro de page sont conservés

AC-03.5  Given 45 objets correspondent à ma recherche
         When  je demande la page 10
         Then  la liste est vide, le total affiché reste 45, et un lien propose de revenir à la
               première page

AC-03.6  Given des objets existent
         When  je demande une page de numéro inférieur à 1 ou non numérique
         Then  la demande est refusée et un message explique que le numéro de page doit être un
               entier supérieur ou égal à 1
```

## 5. Hors périmètre

- Disponibilité sur des dates : filtrer les objets libres sur une période donnée.
- Catégories ou tags : le modèle `Item` n'en a pas.
- Recherche floue : tolérance aux fautes de frappe et tri par pertinence. L'index trigramme sert
  ici à accélérer la recherche de sous-chaîne, pas à mesurer une similarité.
- Autocomplétion pendant la saisie.
- Tri choisi par l'utilisateur : l'ordre est fixe, les plus récents d'abord.
- Taille de page choisie par l'utilisateur : elle est fixée à 20.
- Recherche dans le nom du propriétaire.
- Recherche mot par mot : un texte de plusieurs mots est cherché comme une seule sous-chaîne.
  « perceuse bosch » ne trouve que les objets où les deux mots se suivent.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Pas de nouvelle table ni de nouvelle colonne. Une migration installe les extensions `unaccent` et `pg_trgm`, crée une fonction de normalisation immuable (voir prérequis) et ajoute un seul index GIN trigramme, un index d'expression sur cette fonction appliquée à `titre \|\| ' ' \|\| coalesce(description, '')`. La migration est écrite à la main pour les extensions, la fonction et l'index, comme `282ac4d65b77`, puis relue. Elle est vérifiée par `upgrade`, `downgrade`, `upgrade` et `alembic check`. |
| Modèle métier (règles, où elles sont vérifiées) | Règles dans le service et le repository. Le texte est normalisé avec la même expression que l'index et cherché comme une seule sous-chaîne, la phrase entière. `%`, `_` et le caractère d'échappement sont échappés avant le `LIKE`. Le texte, la disponibilité et le tarif maximum (inclusif : `tarif_jour <= tarif_max`) se combinent. Le tri se fait par `id` décroissant. Le total est calculé par une requête `COUNT(*)` séparée, avec les mêmes filtres et sans `skip` ni `limit`. Une description absente ne fait pas disparaître un objet trouvé par son titre (`coalesce`). |
| API (routes, codes de statut) | `GET /items` garde sa route, son corps de réponse (une liste) et ses paramètres `skip` et `limit`. `q` est validé par Pydantic : les espaces de début et de fin sont retirés, puis un texte vide revient à « pas de recherche », et sinon il faut 3 à 100 caractères (422 sinon). Nouveau paramètre `tarif_max`, strictement positif (422 sinon). Le total des résultats, indépendant de `skip` et `limit`, est renvoyé dans l'en-tête `X-Total-Count`, déclaré dans l'OpenAPI de la route. Un `skip` au-delà du dernier résultat renvoie 200, une liste vide et le total. L'API n'a pas de notion de page, et aucun code d'erreur n'est ajouté. |
| Autorisation (qui a le droit de quoi) | Aucun changement : la liste et la recherche restent publiques, sans jeton. Pas de donnée sensible exposée en plus (le propriétaire est déjà renvoyé avec `id` et `display_name`). |
| Frontend (écrans, formulaires) | Page Objets, renommée « Objets ». Un formulaire GET (texte, case « disponibles seulement » décochée par défaut, tarif maximum) met ses valeurs et le numéro de page dans l'URL. Le frontend valide lui-même le numéro de page (entier `>= 1`, sinon message, AC-03.6) et le convertit en `skip = (page - 1) × 20`, `limit = 20`. Il lit `X-Total-Count` pour afficher le total, la page courante et le nombre de pages. Les liens précédent et suivant gardent les critères. Il affiche le message « aucun objet ne correspond », le lien de retour à la première page quand la page dépasse la dernière, et les messages d'erreur de l'API avec la saisie conservée. |
| Prérequis absents de l'existant | 1) Ni `unaccent` ni `pg_trgm` ne sont installés : seule `btree_gist` l'est. L'image `postgres:16` les fournit, mais il faut un `CREATE EXTENSION`. 2) `unaccent()` n'est pas `IMMUTABLE`, donc PostgreSQL refuse de l'utiliser dans un index d'expression. Il faut une fonction enveloppe immuable qui précise le dictionnaire (`unaccent('unaccent', ...)`), et la requête doit appeler exactement la même expression pour que l'index serve. 3) La base de test est construite par `Base.metadata.create_all` dans `backend/tests/conftest.py`, pas par les migrations. La fixture `engine`, qui ne crée aujourd'hui que `btree_gist`, doit aussi créer les deux extensions et la fonction, avant `create_all`. L'index n'est pas créé par `conftest.py` : il est déclaré dans le modèle `Item`, donc créé par `create_all`, et écrit à la main dans la migration, comme la contrainte `EXCLUDE` de `Reservation`. 4) L'API ne renvoie aucun total, et la liste est triée par `id` croissant. 5) `ApiClient._send` du frontend ne renvoie que le corps JSON : il faut un moyen de lire l'en-tête `X-Total-Count`. `list_items()` n'envoie aujourd'hui que `limit`. 6) Aucun jeu de 200 000 objets hors de `tp-db/`. Il faut une base de mesure séparée, remplie par un script versionné dans le dépôt, sans toucher à `tp-db/` ni aux bases `gearshare` et `gearshare_test`. 7) `q` n'a aujourd'hui ni longueur minimale ni maximale, et `%` et `_` n'y sont pas échappés. |

### 6.2. Risques

- **Sécurité** : la recherche est publique et un motif court pourrait forcer une lecture complète
  de la table à chaque appel, d'où le refus sous 3 caractères et au-delà de 100. Le texte passe
  en paramètre lié par SQLAlchemy, donc pas d'injection SQL. En revanche, sans échappement, `%`
  et `_` changent le sens de la recherche (AC-01.5). Le frontend doit échapper le texte réaffiché
  (Jinja le fait par défaut). Le numéro de page n'est validé que par le frontend, mais un client
  qui appelle l'API directement reste borné par la validation existante de `skip` (`>= 0`) et de
  `limit` (1 à 100).
- **Données existantes** : les objets existants sont indexés à la création de l'index. Les
  descriptions `NULL` doivent être gérées. Le corps de `GET /items` reste une liste, et le
  frontend actuel reste valide. En revanche, le tri par `id` décroissant change l'ordre de la
  liste : les deux tests existants qui supposent l'ordre croissant
  (`test_lister_avec_skip_et_limit_renvoie_la_bonne_tranche` et
  `test_lister_sans_limit_renvoie_20_items_au_plus`) doivent être adaptés. La nouvelle contrainte
  de longueur sur `q` modifie aussi le contrat d'un paramètre existant : un client qui envoie
  `q=ve` recevra désormais un refus. Aucun test actuel n'utilise `q`. Le SQL des extensions et
  de la fonction existe en deux endroits, la migration et `conftest.py`. L'index, lui, est déclaré
  dans le modèle `Item`, qui le fait créer par `create_all` dans la base de test, et il est écrit
  à la main dans la migration. Un écart entre la base de test et la migration ferait passer les
  tests sur un schéma différent de la production. Protection retenue (section 7), en deux
  parties. Un test vérifie avec `EXPLAIN` que la requête de recherche utilise l'index dans la base
  de test : il prouve que la requête et l'index de la base de test (déclaré dans le modèle, avec
  la fonction créée par `conftest.py`) utilisent la même expression, mais pas que la base de test
  et la migration sont identiques. C'est l'`EXPLAIN` refait sur la base migrée lors
  des mesures qui prouve que la requête utilise l'index créé par la migration. Sur la petite
  table d'un test, le planificateur préfère le Seq Scan même quand l'index existe : le test doit
  donc désactiver le Seq Scan (`SET LOCAL enable_seqscan = off`) le temps de l'`EXPLAIN`, sinon
  il échouerait alors que l'index est correct.
- **Performance** : la requête `COUNT(*)` s'exécute à chaque page, en plus de la requête de la
  page, et elle aussi doit utiliser l'index. Les deux sont mesurées séparément. Pour un terme très
  fréquent, le planificateur garde le Seq Scan, ce qui est attendu. Un `OFFSET` élevé reste
  coûteux sur les pages lointaines, mais c'est acceptable à 20 par page. Un index GIN ralentit un
  peu les écritures sur `items`. Si la requête n'appelle pas exactement l'expression indexée,
  l'index est ignoré sans aucune erreur, donc le plan doit être vérifié avec `EXPLAIN`.

### 6.3. Taille estimée

**M**, inchangée. Le travail comprend une migration non triviale (extensions, fonction immuable,
index d'expression) et son équivalent dans `conftest.py`. `GET /items` reçoit une validation de
`q`, le filtre `tarif_max` et l'en-tête `X-Total-Count`, calculé par une requête de total. Côté
frontend, il faut lire cet en-tête, ajouter un formulaire avec pagination et valider le numéro de
page. S'y ajoutent un script de remplissage et une campagne de mesures sur 200 000 objets. Garder
la liste et `skip`/`limit` allège le changement de contrat, et l'entrée d'US-02 dans le MVP coûte
peu, puisque la disponibilité existe déjà dans l'API. Aucune nouvelle table ni règle
d'autorisation.

## 7. Options et compromis

Une ligne par choix structurant. La colonne « Décision » est remplie par vous, pas par l'agent.

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Comment renvoyer le total ? | Réponse enveloppe `{items, total, page, pages}` sur `GET /items` : explicite, mais elle casse le contrat actuel (liste) et les tests existants | Garder la liste et ajouter un en-tête `X-Total-Count` : contrat inchangé, mais le total est moins visible et moins bien documenté dans OpenAPI. Variante C : nouvelle route dédiée à la recherche, `GET /items` inchangé | B, en-tête X-Total-Count. Le corps de GET /items reste une liste. Seul l'ordre change (plus récents d'abord), ce qui oblige à adapter deux tests existants. L'en-tête est déclaré dans l'OpenAPI pour rester documenté. |
| Comment paginer côté API ? | Paramètre `page` (à partir de 1) avec une taille fixe de 20 : colle à l'écran et rend `skip` et `limit` inutiles | Garder `skip` et `limit`, et le frontend convertit le numéro de page : contrat existant préservé, plus de liberté pour d'autres clients | B, on garde skip et limit. Le numéro de page est une notion d'écran : le frontend le valide (AC-03.6) et le convertit. Avec l'en-tête, l'API reste compatible avec l'existant. |
| Sur quoi poser l'index trigramme ? | Index d'expression GIN sur la fonction immuable appliquée à `titre \|\| ' ' \|\| coalesce(description, '')` : pas de nouvelle colonne, mais la requête doit répéter exactement l'expression | Colonne générée stockée (texte normalisé) indexée en GIN : requête plus simple, mais la colonne est dupliquée sur chaque ligne et la migration est plus lourde | A, index d'expression. Pas de colonne en double. Le risque d'une expression différente dans la requête est couvert par la vérification du plan avec EXPLAIN. |
| Un ou deux index ? | Un seul index sur titre et description concaténés : une seule condition `LIKE` | Deux index, un par colonne, avec une condition `OR` : PostgreSQL combine les deux (BitmapOr), plus fin mais plus coûteux en écriture | A, un seul index. Une seule condition, plus simple à mesurer. Le BitmapOr n'apporte rien à notre échelle. |
| Comment calculer le total ? | Deux requêtes, une `COUNT(*)` et une page : simple, chacune mesurable séparément avec `EXPLAIN ANALYZE` | Une seule requête avec `count(*) OVER ()` : un aller-retour en moins, mais total absent quand la page est vide (AC-03.5) | A, deux requêtes. Une page vide doit quand même donner le total (AC-03.5), et chaque requête se mesure séparément. |
| Où créer extensions, fonction et index pour les tests ? | Dans la fixture `engine` de `conftest.py`, à côté de `btree_gist` : simple, mais le SQL existe en deux endroits | Construire la base de test en appliquant les migrations Alembic : une seule source de vérité, mais cela change toute la mise en place des tests | A, dans conftest.py pour les extensions et la fonction. L'index est déclaré dans le modèle Item et écrit dans la migration, comme la contrainte EXCLUDE, pour qu'alembic check ne le voie pas en trop. Refaire la mise en place des 216 tests dépasse cette feature. Le risque d'écart avec la migration est réel : un test vérifie avec EXPLAIN que la requête utilise bien l'index dans la base de test, et la même vérification est refaite sur la base migrée lors des mesures. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02 et US-03. On cherche dans le titre et la description sans tenir compte
  des accents, avec index trigramme. Les filtres disponibilité et tarif maximum s'y ajoutent,
  ainsi que la pagination avec le total. C'est le cœur de l'hypothèse et de la mesure.
- **V2** : aucune story prévue à ce stade.
- **Plus tard / backlog** : recherche mot par mot, disponibilité sur des dates, catégories,
  recherche floue avec tri par pertinence, autocomplétion, tri au choix, recherche par
  propriétaire.

## 9. Questions ouvertes

Tranchées le 11/12 :

- Plusieurs mots : la phrase entière est cherchée comme une seule sous-chaîne. « perceuse bosch » ne trouve que les objets où les deux mots se suivent. La recherche mot par mot passe au backlog.
- Le tarif maximum est inclusif (inférieur ou égal).
- Les 3 et 100 caractères se comptent après retrait des espaces de début et de fin.
- La case « disponibles seulement » n'est pas cochée par défaut, comme aujourd'hui. Le titre de la page devient « Objets ».
- Mesure : une base séparée, remplie par un script versionné dans le dépôt, sans toucher à tp-db/ ni aux bases gearshare et gearshare_test. Le détail se décide au plan.
- US-02 entre dans le MVP.
