# Plan d’implémentation — Tableau de bord du prêteur

**Fiche** : [fiche.md](./fiche.md)

**Statut** : validé

## 1. Rappel du périmètre

- User story couverte : US-01.
- MVP : fournir au prêteur connecté les statistiques de chacun de ses objets, leur total, le tri déterministe, les taux, les jours prêtés ou réservés et le revenu estimé au tarif actuel; afficher l’état vide et protéger les données.
- Hors plan : filtres temporels, export, graphiques, statistiques emprunteur, comparaisons et statistiques globales de plateforme.

Une étape correspond à un commit cohérent, testable et relisible indépendamment. Les tests backend sont lancés depuis le conteneur avec des chemins `tests/...`.

## 2. Décisions retenues

- L’API expose `GET /stats` et ne reçoit aucun identifiant de prêteur. Le service utilise l’identité issue de `CurrentUser`.
- Le repository exécute une seule requête d’agrégation avec `LEFT OUTER JOIN`, pour conserver les objets sans réservation. Les compteurs et sommes sont groupés par objet; les lignes sont triées par nombre de réservations décroissant, titre croissant, puis identifiant croissant.
- Toutes les réservations sont comptées dans les demandes reçues. Les demandes acceptées sont celles de statut `active` ou `terminee`; les taux excluent les demandes `en_attente` et `annulee`, et les jours prêtés ou réservés excluent tous les statuts sauf `active` et `terminee`.
- Les jours utilisent les dates prévues, avec la date de fin exclue. Le revenu est calculé avec le tarif journalier actuel.
- Le revenu reste un `Decimal` de bout en bout, sans conversion en `float`. Le schéma Pydantic expose un `Decimal`, sérialisé en chaîne dans le JSON (par exemple `"42.50"`); les tests API comparent cette chaîne, et le frontend l’affiche telle quelle suivie de « € ».
- Les taux sont des pourcentages entiers arrondis avec `ROUND_HALF_UP`. Sans décision, la valeur API est `null`, présentée dans l’interface par « pas encore de décision ».
- Le total est calculé à partir des agrégats par objet; son taux est recalculé sur le nombre total de demandes acceptées et refusées, sans moyenner les taux par objet.
- Aucune migration n’est nécessaire : le schéma et les statuts requis existent déjà.
- Le `401` du visiteur est testé côté API. La redirection, les libellés, l’état vide et la légende sont vérifiés dans la recette manuelle du navigateur; ils ne sont pas simulés par des tests backend.
- Le `401` frontend reste pris en charge par le gestionnaire global de `frontend/app/main.py`; le router du tableau de bord ne l’intercepte pas.

## 3. Étapes

### Étape 1 — Repository, service et calculs

- **Objectif** : produire les agrégats par objet et le total à partir d’une seule requête SQL, et valider les règles métier au niveau du service.
- **Fichiers touchés** :
  - `backend/app/repositories/stats.py` (nouveau)
  - `backend/app/services/stats.py` (nouveau)
  - `backend/tests/conftest.py`
  - `backend/tests/test_stats.py` (nouveau)
- **Changements** :
  - Ajouter au repository une requête qui filtre les objets par propriétaire, fait un `LEFT OUTER JOIN` sur les réservations, groupe les résultats par objet et calcule les compteurs conditionnels ainsi que la somme des durées des réservations `active` et `terminee`.
  - Utiliser des valeurs de repli à zéro pour les sommes et compteurs sans réservation; ne pas charger les réservations individuellement en Python.
  - Appliquer en base le tri demandé : réservations reçues décroissantes, titre alphabétique, puis identifiant.
  - Ajouter au service le calcul des taux, des revenus et du total. Garder les montants en `Decimal`; multiplier la durée entière par le tarif `Decimal`, préserver deux décimales et ne convertir aucun montant en `float`.
  - Calculer le taux avec les réservations acceptées divisées par les décisions acceptées et refusées. Utiliser `ROUND_HALF_UP` pour l’arrondi entier et `None` en l’absence de décision.
  - Ajouter dans `conftest.py` une fixture de plusieurs objets Alice pour les scénarios de statistiques. Créer les réservations spécifiques à chaque scénario dans les tests.
  - Ne pas ajouter de route ou de schéma à cette étape.
- **Tests à écrire** dans `backend/tests/test_stats.py`, au niveau du service :
  - `test_stats_ac_01_1_objet_sans_reservation_a_zero` : un objet sans réservation apparaît avec tous ses compteurs, jours et revenu à zéro.
  - `test_stats_ac_01_2_repartition_des_statuts` : vérifie les comptes reçus, en attente, acceptés (`active` et `terminee`), refusés et annulés.
  - `test_stats_ac_01_3_taux_et_arrondi_des_moitiees_vers_le_haut` : vérifie le calcul des décisions et qu’un taux de 12,5 % devient 13 %.
  - `test_stats_ac_01_4_taux_absent_sans_decision` : les statuts en attente et annulé seuls donnent un taux absent.
  - `test_stats_ac_01_5_jours_et_revenu` : vérifie les dates prévues avec fin exclue, les réservations actives à venir, les seuls statuts retenus et le tarif actuel; compare les montants à des `Decimal`.
  - `test_stats_ac_01_6_total` : vérifie les sommes des compteurs, jours et revenus ainsi que le taux recalculé à partir des décisions totales.
  - `test_stats_ac_01_1_tri_et_departage` : vérifie le tri décroissant, puis le départage par titre et identifiant.
  - `test_stats_ac_01_1_une_seule_requete_sql` : compte les requêtes exécutées pour obtenir les agrégats et vérifie qu’il n’y en a qu’une.
- **Critères d’acceptation couverts** : AC-01.1 à AC-01.6 pour les calculs et le tri.
- **À savoir expliquer** :
  - pourquoi le `LEFT OUTER JOIN` conserve les objets sans réservation ;
  - comment les agrégats conditionnels répartissent les statuts ;
  - pourquoi le taux global doit être recalculé à partir des décisions totales ;
  - comment `ROUND_HALF_UP` traite les moitiés ;
  - pourquoi les revenus restent en `Decimal`.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_stats.py
  ```

### Étape 2 — Schéma, route API et cas OpenAPI

- **Objectif** : exposer les statistiques du prêteur authentifié et vérifier les refus, l’isolation des données et la réponse sans objet.
- **Fichiers touchés** :
  - `backend/app/schemas/stats.py` (nouveau)
  - `backend/app/routers/stats.py` (nouveau)
  - `backend/app/main.py`
  - `backend/tests/test_stats_api.py` (nouveau)
  - `backend/tests/test_openapi.py`
- **Changements** :
  - Définir les schémas de réponse des lignes et du total. Le champ de revenu est un `Decimal` Pydantic et sa sérialisation JSON doit être une chaîne à deux décimales, par exemple `"42.50"`.
  - Ajouter `GET /stats`, protégé par `CurrentUser`, sans paramètre d’identité, et connecter le service existant.
  - Documenter le `401` dans OpenAPI avec le schéma d’erreur existant, puis inclure le router dans `backend/app/main.py`.
  - Laisser le backend ignorer un éventuel `owner_id` fourni comme paramètre de requête : il ne doit jamais influencer l’identité ni les statistiques renvoyées.
- **Tests à écrire** dans `backend/tests/test_stats_api.py` :
  - `test_stats_ac_01_7_aucun_objet` : une réponse sans objet contient une liste vide, un total à zéro et un taux `null`.
  - `test_stats_ac_01_8_visiteur_renvoie_401` : un visiteur reçoit `401`.
  - `test_stats_ac_01_9_objets_d_un_autre_preteur_absents` : les statistiques ne contiennent ni les objets ni les réservations d’un autre propriétaire, même si Alice a fait une demande sur cet objet.
  - `test_stats_ac_01_9_parametre_owner_id_ignore` : Alice appelle `GET /stats?owner_id=<id de Bob>` et reçoit ses propres statistiques, sans celles de Bob.
  - `test_stats_ac_01_5_revenu_json_est_une_chaine_decimal` : compare la valeur JSON du revenu à une chaîne, par exemple `"42.50"`, et jamais à un `float`.
  - Ajouter `GET /stats` et la réponse `401` attendue à la matrice OpenAPI dans `backend/tests/test_openapi.py`.
- **Critères d’acceptation couverts** : AC-01.7 à AC-01.9, et contrat JSON d’AC-01.5.
- **À savoir expliquer** :
  - comment le router obtient l’identité exclusivement depuis le jeton ;
  - pourquoi le `owner_id` de la requête ne change pas le propriétaire consulté ;
  - comment Pydantic sérialise un `Decimal` en chaîne JSON ;
  - pourquoi l’accès visiteur est un `401` et comment il est documenté dans OpenAPI.
- **Vérification** (chemins relatifs au conteneur backend) :

  ```bash
  docker compose run --rm backend pytest tests/test_stats_api.py tests/test_openapi.py
  ```

### Étape 3 — Frontend

- **Objectif** : afficher les statistiques et leurs conventions sur une page accessible depuis la navigation, sans contourner le gestionnaire global du `401`.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/main.py`
  - `frontend/app/routers/stats.py` (nouveau)
  - `frontend/app/templates/base.html`
  - `frontend/app/templates/stats/tableau.html` (nouveau)
- **Changements** :
  - Ajouter à `ApiClient` un appel à `GET /stats` qui transmet le jeton reçu en argument; ne pas conserver le jeton dans le client partagé.
  - Ajouter et enregistrer le router frontend `/tableau-de-bord`. Laisser les erreurs `401` remonter au gestionnaire global de `frontend/app/main.py`.
  - Ajouter dans `base.html` une entrée « Tableau de bord » visible pour une session connectée.
  - Afficher les objets dans l’ordre reçu de l’API, leurs compteurs, leurs jours et leurs taux. Pour un taux nul, afficher « pas encore de décision ».
  - Afficher le montant `Decimal` comme chaîne JSON inchangée, suivie de « € »; ne pas le convertir en `float` ni le reformater côté frontend.
  - Pour un compte sans objet, afficher « Vous n’avez encore publié aucun objet » et les compteurs, jours et revenus à zéro, avec « pas encore de décision » pour le taux global.
  - Ajouter sous le tableau une courte légende indiquant que le taux exclut les demandes en attente et annulées, que les jours sont calculés sur les dates prévues avec la date de fin exclue, et que le revenu utilise le tarif journalier actuel.
- **Tests automatisés** : pas de faux tests backend pour les libellés, l’état vide ou la redirection navigateur. Leur vérification est réservée à l’étape 4 et à la recette manuelle.
- **Critères d’acceptation couverts** : AC-01.1 à AC-01.9 pour l’affichage, la navigation et les comportements frontend.
- **À savoir expliquer** :
  - comment `ApiClient` transmet le jeton sans le stocker dans un client partagé ;
  - pourquoi le router frontend ne gère pas lui-même les `401` ;
  - comment la chaîne JSON du revenu est affichée sans conversion ;
  - quelles conventions rappelle la légende.
- **Vérification** : effectuer les tests manuels de la page à l’étape 4.

### Étape 4 — Recette finale

- **Objectif** : contrôler la correspondance critères/tests, lancer les vérifications globales et jouer la recette navigateur.
- **Fichiers touchés** : aucun; vérifications uniquement.
- **Contrôles** :
  - Vérifier que chaque AC dispose d’un test automatisé pertinent ou, pour les éléments observables seulement dans le navigateur, d’une étape de recette manuelle.
  - Lancer toute la suite backend et le lint du projet.
  - Exécuter tous les parcours de la recette manuelle ci-dessous.
- **Critères d’acceptation couverts** : AC-01.1 à AC-01.9.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest
  docker run --rm -v "$PWD":/src -w /src python:3.12-slim \
    sh -c "pip install -q ruff==0.17.3 && ruff check backend frontend"
  docker compose up --build
  ```

  Lancer les vérifications depuis le dépôt; les chemins de test passés à pytest dans le conteneur backend restent relatifs, sous `tests/`.

## 4. Traçabilité critères → tests

| Critère | Test ou vérification | Étape |
|---|---|---|
| AC-01.1 | `test_stats_ac_01_1_objet_sans_reservation_a_zero`; `test_stats_ac_01_1_tri_et_departage`; `test_stats_ac_01_1_une_seule_requete_sql`; recette de la ligne et du tri | 1, 3 et 4 |
| AC-01.2 | `test_stats_ac_01_2_repartition_des_statuts`; recette de l’affichage des répartitions | 1, 3 et 4 |
| AC-01.3 | `test_stats_ac_01_3_taux_et_arrondi_des_moitiees_vers_le_haut`; recette de l’affichage du pourcentage | 1, 3 et 4 |
| AC-01.4 | `test_stats_ac_01_4_taux_absent_sans_decision`; recette de « pas encore de décision » | 1, 3 et 4 |
| AC-01.5 | `test_stats_ac_01_5_jours_et_revenu`; `test_stats_ac_01_5_revenu_json_est_une_chaine_decimal`; recette des jours, du libellé et du montant | 1 à 4 |
| AC-01.6 | `test_stats_ac_01_6_total`; recette du total | 1, 3 et 4 |
| AC-01.7 | `test_stats_ac_01_7_aucun_objet`; recette du message d’état vide et des zéros | 2 à 4 |
| AC-01.8 | `test_stats_ac_01_8_visiteur_renvoie_401`; recette de la redirection vers la connexion | 2 à 4 |
| AC-01.9 | `test_stats_ac_01_9_objets_d_un_autre_preteur_absents`; `test_stats_ac_01_9_parametre_owner_id_ignore`; recette d’isolation | 2 à 4 |

## 5. Migration et retour arrière

- Aucune migration n’est nécessaire : aucun changement de schéma ni de donnée persistée.
- Aucun `downgrade` n’est à créer.
- Pour annuler la fonctionnalité, retirer le router, service, repository, schéma et tests API, puis la méthode et la page frontend ainsi que son entrée dans `base.html`. Les données existantes restent intactes.

## 6. Recette manuelle

1. Démarrer l’application avec `docker compose up --build`. Préparer Alice avec plusieurs objets, dont un sans réservation, des réservations de statuts variés et une réservation `active` dont le créneau est à venir. Préparer aussi un objet appartenant à Bob sur lequel Alice a envoyé une demande.
2. Se connecter comme Alice et ouvrir « Tableau de bord ». Vérifier une ligne par objet, le tri décroissant puis le départage par titre et identifiant, les répartitions, les jours et le taux.
3. Vérifier un cas de taux à 12,5 % affiché comme 13 %, le libellé « jours prêtés ou réservés » et un revenu affiché avec ses deux décimales suivies de « € ». Confirmer visuellement que le montant correspond à la chaîne reçue, sans perte de zéros finaux.
4. Lire la légende sous le tableau et vérifier qu’elle rappelle l’exclusion des demandes en attente et annulées du taux, les dates prévues avec date de fin exclue pour les jours, et le tarif actuel pour le revenu.
5. Vérifier qu’un objet sans réservation apparaît avec ses indicateurs à zéro et « pas encore de décision », et qu’aucun objet ni aucune activité de Bob n’apparaît.
6. Avec un compte sans objet, vérifier « Vous n’avez encore publié aucun objet », les compteurs, jours et revenus à zéro et « pas encore de décision » pour le taux global.
7. Se déconnecter, ouvrir directement `/tableau-de-bord` et vérifier la redirection vers `/connexion`; se reconnecter et vérifier le retour à la page demandée. Tester également `GET /stats?owner_id=<id de Bob>` avec la session d’Alice et confirmer que seules ses statistiques sont affichées.
