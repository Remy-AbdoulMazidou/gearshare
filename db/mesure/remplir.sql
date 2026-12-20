-- Remplit la base de mesure gearshare_mesure : 5 propriétaires et 200 000 objets.
-- Feature recherche, étape 6 du plan (docs/features/recherche/plan.md).
--
-- La base doit être migrée avant (service migrate). Le script vide puis remplit
-- users et items : il refuse donc de tourner sur une autre base que gearshare_mesure.
--
-- Lancement :
--   docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d gearshare_mesure' < db/mesure/remplir.sql
--
-- Répartition voulue pour la métrique :
--   - terme rare « théodolite » : 5 objets seulement (titre) ;
--   - terme fréquent « bon état » : 95 % des objets (description), soit 190 000 ;
--   - les autres objets n'ont ni « théodolite » ni « état », et une sur deux n'a pas
--     de description (coalesce de l'expression de recherche).

\set ON_ERROR_STOP on

DO $$
BEGIN
    IF current_database() <> 'gearshare_mesure' THEN
        RAISE EXCEPTION 'remplir.sql ne tourne que sur gearshare_mesure, pas sur %',
            current_database();
    END IF;
END
$$;

BEGIN;

-- Le script peut être relancé : on repart de tables vides.
TRUNCATE users, items RESTART IDENTITY CASCADE;

INSERT INTO users (email, password_hash, display_name)
SELECT
    'proprietaire' || n || '@mesure.test',
    'x',  -- pas un vrai hachage : ces comptes ne servent qu'à posséder des objets
    'Propriétaire ' || n
FROM generate_series(1, 5) AS n;

WITH proprietaires AS (
    SELECT array_agg(id ORDER BY id) AS ids FROM users
)
INSERT INTO items (owner_id, titre, description, tarif_jour, disponible)
SELECT
    p.ids[1 + g % 5],
    CASE
        WHEN g % 40000 = 0 THEN 'Théodolite de chantier n° ' || g
        ELSE (ARRAY[
            'Vélo de ville',
            'Échelle télescopique',
            'Perceuse à percussion',
            'Tente deux places',
            'Projecteur vidéo',
            'Scie sauteuse',
            'Appareil photo reflex',
            'Raquette de tennis',
            'Câble électrique 20 m',
            'Ponceuse orbitale',
            'Guitare acoustique',
            'Trottinette électrique'
        ])[1 + g % 12] || ' n° ' || g
    END,
    CASE
        WHEN g % 20 <> 0 THEN (ARRAY[
            'Très bon état, peu servi.',
            'Bon état général, notice fournie.',
            'En bon état, prêté avec sa housse.',
            'Matériel récent en bon état, à récupérer à l''ESIEE.'
        ])[1 + g % 4]
        WHEN g % 40 = 0 THEN NULL
        ELSE 'Quelques rayures, fonctionne parfaitement.'
    END,
    ((g * 7919) % 4900 + 100) / 100.0,  -- de 1,00 € à 49,99 €
    g % 3 <> 0                          -- environ deux objets sur trois disponibles
FROM generate_series(1, 200000) AS g, proprietaires AS p;

COMMIT;

ANALYZE users;
ANALYZE items;
