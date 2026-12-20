# Revue de la feature recherche

Décisions et vérifications faites par moi. Agent : Claude Code (Opus 5.5) pour la fiche, le
plan, le code et la relecture. Relectures des diffs faites avec l'aide de Claude (chat), texte
mis en forme avec son aide.

## 1. Revue par le relecteur

Conversation neuve de Claude Code (après `/clear`), avec `.github/agents/relecteur.agent.md`
comme consignes. 5 défauts remontés.

| Défaut remonté | Décision | Raison |
|---|---|---|
| 1. Un caractère NUL dans `q` donne une 500 | Accepté | Vérifié par curl avant la correction. PostgreSQL refuse le caractère NUL dans un texte. Refusé maintenant en 422 avec un message en français. Défaut déjà présent avant la feature. |
| 2. `tarif_max` sans borne haute : débordement et arrondi à `NUMERIC(8, 2)` | Accepté en partie | Le relecteur ne pouvait pas le vérifier. Vérifié avec l'aide de Claude (chat) : SQLAlchemy n'ajoute aucune conversion en `NUMERIC(8, 2)` sur ce paramètre, donc pas d'arrondi (test 4.995 face à un objet à 5 € : absent) ni de débordement à 1 000 000. Seul un exposant géant (`1e200000`) donnait une 500. Corrigé en ramenant tout tarif au-dessus de 999 999,99, le maximum de la colonne, à cette valeur, sans nouveau message. |
| 3. Pas de test automatique pour AC-03.4 et AC-03.6 | Refusé | Le dépôt n'a aucune infrastructure de test pour le frontend. Ces critères sont couverts par la recette manuelle, comme AC-05.6 à AC-05.8 de la feature demande de prêt. Le plan le prévoyait déjà dans sa traçabilité. |
| 4. `page=2_0` accepté comme page 20 | Accepté | `int()` accepte aussi `+2` et les chiffres pleine chasse. Le frontend n'accepte plus que les chiffres ASCII. Vérifié par curl. |
| 5. Le downgrade supprime `unaccent` et `pg_trgm` même s'ils existaient avant | Accepté, en documentation | Noté dans la section 5 du plan. La migration n'est pas modifiée, AGENTS.md interdit de modifier une migration appliquée. |

En relisant le correctif du défaut 2, j'ai trouvé le cas inverse : un tarif minuscule
(`1e-200000`) donnait encore une 500, vérifié par curl. Corrigé en arrondissant le tarif au
centime inférieur. Le résultat est identique, puisque tous les tarifs en base sont au centime
près.

Le relecteur n'a rien trouvé à redire sur les couches, la base et la sécurité. Il a relevé les
trois fichiers hors plan (`backend/alembic/env.py`, le correctif de `skip`, celui de la virgule),
tous tracés dans le journal comme mes décisions.

Revue Copilot de la PR #11 (niveau Lite) : 2 défauts, acceptés tous les deux. L'index exclu d'`alembic check` l'était même absent de la base, il ne l'est plus que s'il existe des deux côtés (vérifié en le supprimant sur `gearshare_mesure`). Une page de plusieurs milliers de chiffres donnait une 500, défaut introduit par le correctif du défaut 4 : au-delà de 100 chiffres, 422 avec « Le numéro de page est trop grand. ».

## 2. Ma revue étape par étape

| Étape | Défaut | Correction |
|---|---|---|
| Fiche | Ma raison pour la ligne « base de test » de la section 7 était fausse : upgrade, downgrade et `alembic check` ne prouvent pas que `conftest.py` crée la même chose que la migration. Signalé par l'agent. | Remplacée par deux vérifications : un test EXPLAIN dans la base de test, et l'EXPLAIN sur la base migrée lors des mesures |
| Plan | Le tri par id décroissant cassait deux tests existants, alors que la fiche disait que les tests restaient valides. Un index absent du modèle aurait été vu en trop par `alembic check`. Relevés par l'agent pendant le plan. | Attentes des deux tests adaptées. Index déclaré dans le modèle. Décisions de la section 7 mises à jour par moi. Médiane de 5 exécutions ajoutée au protocole de mesure. |
| 1. Index | `alembic check` voyait une fausse différence sur l'expression de l'index, à cause des parenthèses que PostgreSQL ajoute | Un seul essai d'alignement, sans effet. Exclusion de ce seul index dans `backend/alembic/env.py`, vérifié autrement par EXPLAIN |
| 2. Recherche | Risque que la requête et l'index n'utilisent pas la même expression | Expression définie une seule fois (`TEXTE_RECHERCHE`). Une mutation avec `concat` fait échouer le test EXPLAIN |
| 3. Filtres et total | Rien à corriger | Conditions construites à un seul endroit (`_filtres`) pour la page et le total |
| 4. API | Messages de `skip` et `limit` restés en anglais | Gardés : le frontend calcule ces valeurs, un utilisateur ne peut pas voir ces messages |
| 5. Frontend | « page 1 sur 0 » avec zéro résultat. Une page énorme donnait une 500 (`skip` sans borne, défaut d'avant la feature, trouvé par l'agent). La virgule décimale française était refusée dans le tarif. | Au moins une page. `skip` borné à la limite de PostgreSQL. Virgule remplacée par un point avant l'appel à l'API |
| 6. Base de mesure | La commande du plan écrivait le mot de passe en clair | Non suivie par l'agent, identifiants lus dans `.env` |
| 7. Mesures | Rien à corriger | Mesures lancées par moi, résultats dans `MESURES.md`, avec la limite connue sur le total d'un terme fréquent |

## 3. Bilan

- 255 tests, lint propre, `alembic check` sans différence, recette manuelle conforme.
- Métrique technique vérifiée : environ 2 400 fois plus rapide sur la page et 2 900 fois sur le
  total pour un terme rare. Pas de gain pour un terme fréquent, comme prévu.
- Cinq 500 corrigées en tout (`skip` énorme, caractère NUL, tarif géant, tarif minuscule, page
  trop longue), dont deux existaient avant la feature et une venait d'un de mes correctifs. Aucune n'était couverte par un critère de la fiche :
  les cas limites d'une entrée publique méritaient une ligne dans la fiche dès le départ.
