# Mesures EXPLAIN ANALYZE (feature recherche, étape 7)

Mesures lancées par moi dans `psql` le 19/12/2026, sur la base `gearshare_mesure`.
Texte mis en forme avec l'aide de Claude (chat), qui m'a aussi aidé à lire les plans.

## 1. Protocole

- Base : `gearshare_mesure`, migrée par le service `migrate` puis remplie par
  `db/mesure/remplir.sql`. Elle contient 200 000 objets : « théodolite » dans 5 objets (terme
  rare) et « bon état » dans 190 000 objets, soit 95 % (terme fréquent). `ANALYZE items` à la fin
  du remplissage.
- Requêtes : `db/mesure/requetes.sql`. Elles sont copiées du SQL réellement émis par le
  repository, paramètres remplacés par des valeurs littérales. On cherche « theodolite » et
  « etat », sans accent, pour exercer `unaccent`.
- Avant l'index : `DROP INDEX items_recherche_trgm_idx` dans une transaction annulée par
  `ROLLBACK`. L'index revient intact après la mesure.
- Chaque requête est lancée 5 fois. Je note le nœud principal, la médiane des 5
  « Execution Time » et le nombre de lignes. Le nœud est le même sur les 5 exécutions.

Commande utilisée :

```bash
docker compose exec -T db sh -c 'psql -a -U "$POSTGRES_USER" -d gearshare_mesure' < db/mesure/requetes.sql > /tmp/mesures-recherche.txt 2>&1
```

## 2. Résultats

| Requête | Avant l'index | Après l'index | Gain |
|---|---|---|---|
| theodolite, page | Parallel Seq Scan, 84.652 ms | Bitmap Index Scan sur `items_recherche_trgm_idx`, 0.035 ms | environ 2 400 fois |
| theodolite, total | Parallel Seq Scan, 84.668 ms | Bitmap Index Scan sur `items_recherche_trgm_idx`, 0.029 ms | environ 2 900 fois |
| etat, page | Index Scan Backward using `items_pkey`, 0.037 ms | Index Scan Backward using `items_pkey`, 0.039 ms | aucun |
| etat, total | Parallel Seq Scan, 87.139 ms | Bitmap Index Scan sur `items_recherche_trgm_idx`, 88.605 ms | aucun |

Lignes renvoyées : 5 objets et un total de 5 pour « theodolite », 20 objets et un total de
190 000 pour « etat ».

## 3. Ce que montrent les plans

### Terme rare : l'index fait le travail attendu

Sans index, PostgreSQL ne sait pas où sont les 5 théodolites. Il lit toute la table avec 3
processus en parallèle (`loops=3`), chacun écartant 66 665 lignes. Avec l'index trigramme, le
motif est découpé en morceaux de 3 caractères, l'index renvoie directement les 5 objets qui les
contiennent tous, et PostgreSQL ne lit que ces 5 lignes.

La première exécution « après » a pris 0.086 ms, les 4 suivantes environ 0.03 ms : elle a chargé
l'index en mémoire. Une seule mesure aurait donc donné un chiffre 3 fois trop pessimiste, d'où la
médiane de 5 exécutions.

### Terme fréquent, page : la clé primaire suffit

La page demande les 20 objets les plus récents (`ORDER BY id DESC LIMIT 20`). Comme 95 % des
objets contiennent « etat », PostgreSQL parcourt la clé primaire à l'envers et s'arrête dès qu'il
a trouvé 20 objets : 22 lignes lues, 2 écartées. L'index trigramme serait pire ici, puisqu'il
renverrait 190 000 objets à trier. Le planificateur a fait le bon choix, avec ou sans index.

### Terme fréquent, total : pas de gain, limite connue

Le `COUNT(*)` doit compter les 190 000 objets qui correspondent. L'index trouve les candidats en
5 ms, mais PostgreSQL doit ensuite relire chacun d'eux dans la table pour revérifier le `LIKE`.
Lire 95 % de la table coûte autant que la lire en entier : environ 88 ms dans les deux cas.

C'est une limite de la solution : sur un terme présent presque partout, le total de la pagination
reste à environ 90 ms pour 200 000 objets. À l'échelle de GearShare, c'est invisible. Sur un
catalogue beaucoup plus grand, il faudrait un total approximatif ou plafonné. Ce n'est pas fait
dans cette feature.

### Les statistiques de l'expression

Pour « etat », PostgreSQL estimait environ 1 600 objets sans l'index (`rows=1600`), et 181 818
avec l'index, pour 190 000 en réalité. `ANALYZE` calcule des statistiques sur les colonnes, pas
sur l'expression normalisée de la recherche. Sans index, PostgreSQL devine donc d'après la
longueur du motif. Un index d'expression fait calculer des statistiques sur l'expression
indexée : l'index aide aussi le planificateur à prévoir le nombre de lignes, donc à choisir son
plan.

## 4. Bilan par rapport à la fiche

- Métrique technique : vérifiée. Pour un terme rare, Bitmap Index Scan à la place du Seq Scan, et
  un temps divisé par plus de 2 000, sur la page comme sur le total. Pour un terme fréquent, pas
  de gain, comme la fiche le prévoyait. PostgreSQL a utilisé l'index pour le total au lieu de
  garder le Seq Scan, sans différence de temps.
- Cet `EXPLAIN` sur la base migrée prouve que la requête de l'application utilise l'index créé
  par la migration. Le test `test_recherche_requete_utilise_l_index_trigramme` le vérifie de son
  côté dans la base de test.
- Métrique fonctionnelle : « velo » trouve « Vélo de ville », vérifié par le test
  `test_recherche_ac_01_1_velo_trouve_velo_de_ville` et pendant la recette.
