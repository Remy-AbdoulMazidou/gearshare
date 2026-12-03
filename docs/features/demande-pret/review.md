# Revue de la feature demande de prêt

Décisions et vérifications faites par moi. Texte mis en forme avec l'aide de Claude.

## 1. Revue par le relecteur

Conversation neuve, mode Plan de Copilot avec `.github/agents/relecteur.agent.md` comme consignes.
Le prompt précisait que le 401 du frontend est laissé au gestionnaire global, pour éviter le faux
positif de la feature avis. 3 défauts remontés.

| Défaut remonté | Décision | Raison |
|---|---|---|
| `ec5c1c72ff38_demande_pret.py:45` : le downgrade convertit en_attente et refusee en annulee, les statuts d'origine sont perdus | Écarté | Choix fait dans ma relecture du plan (remarque 6) : aucune ligne n'est supprimée. Faire échouer le downgrade bloquerait tout retour arrière dès qu'une demande existe. Perte assumée, vérifiée dans psql (réservation 10 passée de refusee à annulee). |
| AC-05.6 à AC-05.8 sans test automatique | Écarté | Décision de ma relecture du plan (remarque 4) : ce sont des boutons et un message du frontend, qui n'a pas de tests automatisés dans le projet. Vérifiés en recette (section 4). |
| `README.md:71` : ligne PostgreSQL 16 hors périmètre | Accepté, gardé | Remarque juste. Le commit 09cf42d note en début de branche deux décisions validées avec l'enseignant (projet en solo, PostgreSQL 16). Il aurait dû avoir sa propre PR. Gardé pour ne pas réécrire un historique déjà poussé. |

Le relecteur n'a pas vu trois points que j'avais relevés : les noms de tests qui se mélangent entre
features (section 2, étape 8), le 403 d'une action qui révèle qu'une demande existe alors que la
lecture renvoie 404, le message d'erreur affiché loin du bouton cliqué.

## 2. Ma revue étape par étape

| Étape du plan | Défaut | Correction |
|---|---|---|
| Plan | Passer la création en attente cassait tous les tests qui supposent une réservation active, sans conftest.py dans le plan. Acceptation sans traduction de IntegrityError, donc 500 en cas de course. Trois faux tests backend pour des boutons du frontend | 12 remarques renvoyées au planificateur |
| 1. Statuts et contrainte | `schemas/reservation.py` absent des fichiers alors que le plan demande d'étendre le Literal. Conversion du downgrade (ma remarque 6) jamais reportée dans l'étape | Literal corrigé à la main |
| 1. Statuts et contrainte | Les tests construisent la base avec create_all, ils ne prouvent rien sur la migration | Migration appliquée, downgrade testé avec une vraie donnée, alembic check sans opération |
| 2. Création en attente | L'ancienne fixture faisait réserver Alice sur son propre objet, la matrice d'annulation ne distinguait pas propriétaire et emprunteur | Étape en deux temps (liste des tests cassés avant correction), fixture créée en base avec Bob, tiers joué par Charlie |
| 2. Création en attente | Objet indisponible (409) vérifié avant le propre objet (403). test_ac_01_7 avec Alice emprunteuse de son objet. item_id plus vérifié. Paramètre db inutile | 4 corrections à la main |
| 3. Acceptation | L'emprunteur qui accepte sa propre demande n'était pas testé. Les autres demandes du créneau qui restent en attente non plus | 2 tests complétés |
| 6. Visibilité | `api/deps.py` absent du plan. `GET /reservations/{id}` hors du plan alors que tout utilisateur connecté pouvait lire la demande d'un autre | Ajoutés au prompt (404 si non visible). Décision : borrower_id masqué pour les tiers |
| 7. Interface | 401 attrapé à 5 endroits au lieu du gestionnaire global de la séance 5 (consigne venue du plan et de mon prompt) | Corrigé à la main, vérifié en recette |
| 8. Contrôle final | Le contrôle critère par test était faussé : avis et demande de prêt ont tous deux des tests test_ac_01_1, test_ac_02_1... | Couverture vérifiée nom par nom. Convention de nommage à corriger dans AGENTS.md au début de la feature 03 |

## 3. Mutations

| Règle cassée | Tests qui passent au rouge |
|---|---|
| `borrower_id` retiré de `reservations_pending_no_overlap` | `test_ac_01_9_base_accepte_plusieurs_demandes_sur_meme_creneau` |
| Vérification du propre objet à la création | `test_ac_01_5_demande_sur_son_propre_objet_renvoie_403`, cas `client_alice` de la matrice de création |
| Traduction de IntegrityError dans `activate()` | `test_ac_02_6_acceptation_concurrente_renvoie_409`, seul : c'est le seul test qui protège le savepoint |
| `reject` vérifie l'emprunteur au lieu du propriétaire | `test_ac_03_1`, `test_ac_03_4`, les 3 cas de `test_ac_03_5` |
| `withdraw` vérifie le propriétaire au lieu de l'emprunteur | `test_ac_04_1`, `test_ac_04_4`, les 3 cas de `test_ac_04_5` |
| Nom de l'emprunteur donné à tout le monde | `test_ac_05_2`, `test_ac_05_4` |
| Visiteur qui voit toutes les réservations | `test_ac_05_4` |

## 4. Recette

- 30 critères testables, chacun couvert par au moins un test de la feature. 198 tests verts, lint propre, alembic check sans opération.
- Navigateur, trois comptes (Alice, Bob, et un nom piégé `<b>Charlie</b>`) et un visiteur en navigation privée : demande en attente avec le bon message, deux demandes sur le même créneau, chacun ne voit que sa demande, visiteur sans aucune demande, noms visibles par la propriétaire (nom piégé affiché en texte), acceptation, seconde acceptation refusée avec message, refus, retrait, visiteur renvoyé vers la connexion.

## 5. Limites connues

- Un tiers qui tente d'accepter, refuser ou retirer la demande d'un autre reçoit 403 (exigé par la fiche) alors que la lecture renvoie 404 : l'action révèle que la demande existe.
- Le message d'erreur d'une action s'affiche sous le formulaire de demande, loin du bouton cliqué.
- Le downgrade ne distingue plus une demande refusée d'une demande annulée.
- Les critères du frontend ne sont vérifiés que par la recette manuelle.

## 6. Revue Copilot sur la PR

Niveau Lite. Aucune remarque, verdict « Needs a closer look » : la migration et la protection
contre les acceptations simultanées demanderaient une exécution réelle. Déjà fait avant la PR :
migration appliquée et downgrade testé avec une vraie donnée dans psql, course simulée par un test
qui tourne sur PostgreSQL avec la vraie contrainte `EXCLUDE`, mutation qui prouve que ce test
protège le savepoint. CI verte (lint, tests, build).
