-- Requêtes du protocole de mesure de la recherche (étape 7 du plan,
-- docs/features/recherche/plan.md). Les résultats vont dans
-- docs/features/recherche/MESURES.md, pas dans ce fichier.
--
-- Base : gearshare_mesure, migrée puis remplie par db/mesure/remplir.sql.
--   docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d gearshare_mesure'
-- puis, dans psql : \i /chemin/vers/requetes.sql, ou copier-coller bloc par bloc.
--
-- Origine des requêtes : SQL réellement émis par ItemService.list(q=...) avec
-- SQL_ECHO=true sur gearshare_mesure (skip=0, limit=20). Seuls les paramètres
-- ont été remplacés par des valeurs littérales, casts compris :
--   titre_1 = ' ', coalesce_1 = '', param_1 = 20, param_2 = 0,
--   gearshare_normaliser_1 = '%theodolite%' ou '%etat%'.
-- La requête de la page est suivie d'un SELECT sur users (selectinload des
-- propriétaires, par clé primaire) : elle n'est pas mesurée.
--
-- Chaque requête est lancée 5 fois : la première par EXPLAIN ANALYZE, les 4
-- suivantes par \g, qui relance la dernière requête envoyée. Noter pour chaque
-- mesure le nœud, la médiane des 5 « Execution Time » et le nombre de lignes.

\set ON_ERROR_STOP on
\pset pager off


-- =====================================================================
-- Avant l'index : index supprimé dans une transaction annulée.
-- Les 5 exécutions de chaque requête se font dans cette même transaction.
-- =====================================================================

BEGIN;

DROP INDEX items_recherche_trgm_idx;

-- Avant · theodolite · page
EXPLAIN ANALYZE
SELECT items.id, items.owner_id, items.titre, items.description, items.tarif_jour, items.disponible, items.created_at
FROM items
WHERE gearshare_normaliser(items.titre || ' '::VARCHAR || coalesce(items.description, ''::VARCHAR)) LIKE gearshare_normaliser('%theodolite%'::VARCHAR) ESCAPE '\' ORDER BY items.id DESC
 LIMIT 20::INTEGER OFFSET 0::INTEGER;
\g
\g
\g
\g

-- Avant · theodolite · total
EXPLAIN ANALYZE
SELECT count(*) AS count_1
FROM items
WHERE gearshare_normaliser(items.titre || ' '::VARCHAR || coalesce(items.description, ''::VARCHAR)) LIKE gearshare_normaliser('%theodolite%'::VARCHAR) ESCAPE '\';
\g
\g
\g
\g

-- Avant · etat · page
EXPLAIN ANALYZE
SELECT items.id, items.owner_id, items.titre, items.description, items.tarif_jour, items.disponible, items.created_at
FROM items
WHERE gearshare_normaliser(items.titre || ' '::VARCHAR || coalesce(items.description, ''::VARCHAR)) LIKE gearshare_normaliser('%etat%'::VARCHAR) ESCAPE '\' ORDER BY items.id DESC
 LIMIT 20::INTEGER OFFSET 0::INTEGER;
\g
\g
\g
\g

-- Avant · etat · total
EXPLAIN ANALYZE
SELECT count(*) AS count_1
FROM items
WHERE gearshare_normaliser(items.titre || ' '::VARCHAR || coalesce(items.description, ''::VARCHAR)) LIKE gearshare_normaliser('%etat%'::VARCHAR) ESCAPE '\';
\g
\g
\g
\g

ROLLBACK;


-- =====================================================================
-- Après : index items_recherche_trgm_idx présent (créé par la migration).
-- =====================================================================

-- Après · theodolite · page
EXPLAIN ANALYZE
SELECT items.id, items.owner_id, items.titre, items.description, items.tarif_jour, items.disponible, items.created_at
FROM items
WHERE gearshare_normaliser(items.titre || ' '::VARCHAR || coalesce(items.description, ''::VARCHAR)) LIKE gearshare_normaliser('%theodolite%'::VARCHAR) ESCAPE '\' ORDER BY items.id DESC
 LIMIT 20::INTEGER OFFSET 0::INTEGER;
\g
\g
\g
\g

-- Après · theodolite · total
EXPLAIN ANALYZE
SELECT count(*) AS count_1
FROM items
WHERE gearshare_normaliser(items.titre || ' '::VARCHAR || coalesce(items.description, ''::VARCHAR)) LIKE gearshare_normaliser('%theodolite%'::VARCHAR) ESCAPE '\';
\g
\g
\g
\g

-- Après · etat · page
EXPLAIN ANALYZE
SELECT items.id, items.owner_id, items.titre, items.description, items.tarif_jour, items.disponible, items.created_at
FROM items
WHERE gearshare_normaliser(items.titre || ' '::VARCHAR || coalesce(items.description, ''::VARCHAR)) LIKE gearshare_normaliser('%etat%'::VARCHAR) ESCAPE '\' ORDER BY items.id DESC
 LIMIT 20::INTEGER OFFSET 0::INTEGER;
\g
\g
\g
\g

-- Après · etat · total
EXPLAIN ANALYZE
SELECT count(*) AS count_1
FROM items
WHERE gearshare_normaliser(items.titre || ' '::VARCHAR || coalesce(items.description, ''::VARCHAR)) LIKE gearshare_normaliser('%etat%'::VARCHAR) ESCAPE '\';
\g
\g
\g
\g
