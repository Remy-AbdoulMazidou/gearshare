# Plan d’implémentation — Demande de prêt

Rédigé avec GitHub Copilot (mode Plan) en suivant .github/agents/planificateur.agent.md, relu et corrigé
par Rémy.

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes : US-01, US-02, US-03, US-04, US-05.
- MVP :
  - créer une demande en attente plutôt qu’une réservation active ;
  - empêcher les demandes interdites ou chevauchantes ;
  - accepter, refuser ou retirer une demande ;
  - filtrer les demandes selon les droits du propriétaire et de l’emprunteur ;
  - afficher les demandes et les boutons adaptés dans le frontend ;
  - conserver les réservations actives existantes.
- Hors plan :
  - notifications ;
  - motif de refus ;
  - messagerie ;
  - modification d’une demande ;
  - expiration automatique ;
  - refus automatique des autres demandes ;
  - acceptation automatique ;
  - suppression définitive ;
  - horodatage des réponses.

## 2. Décisions retenues

- Une demande reste une réservation portant le statut `en_attente`.
- Les statuts étendus seront `en_attente`, `active`, `terminee`, `annulee` et `refusee`.
- Accepter une demande fait passer son statut de `en_attente` à `active`.
- Une demande acceptée n’ajoute pas de nouveau statut ni de nouvelle entité.
- Les réservations actives existantes restent actives et ne deviennent pas des demandes.
- Une demande crée une réservation active uniquement lors de son acceptation.
- Les demandes annulées et refusées restent conservées.
- Une demande en attente peut chevaucher une autre demande d’un autre emprunteur.
- Un même emprunteur ne peut pas avoir deux demandes en attente qui se chevauchent sur le même objet.
- Routes proposées :
  - `POST /reservations` : création d’une demande en attente ;
  - `POST /reservations/{reservation_id}/accepter` : acceptation ;
  - `POST /reservations/{reservation_id}/refuser` : refus ;
  - `POST /reservations/{reservation_id}/retirer` : retrait ;
  - `POST /reservations/{reservation_id}/annuler` : annulation conservée pour une réservation active ;
  - `PATCH /reservations/{reservation_id}` : annulation conservée avec le contrat actuel.
  - L’annulation existante via `POST /reservations/{reservation_id}/annuler` et via `PATCH /reservations/{reservation_id}` ne s’applique toujours qu’aux réservations actives.
  - Retirer via `POST /reservations/{reservation_id}/retirer` est la seule action dédiée à une demande en attente côté emprunteur.
- `GET /reservations` devient accessible sans jeton mais filtre les réservations côté serveur :
  - propriétaire : toutes les demandes de l’objet ;
  - emprunteur : ses propres demandes ;
  - tiers : aucune demande privée, uniquement les réservations actives ;
  - visiteur : aucune demande privée, uniquement les réservations actives.
- Les réponses privées contiennent `borrower_id` et `borrower_display_name`.
- `borrower_display_name` reçoit le nom d’affichage uniquement pour le propriétaire de l’objet.
- Pour l’emprunteur concerné, les autres utilisateurs connectés et les visiteurs, `borrower_display_name` vaut `None`.
- Personne d’autre que le propriétaire ne doit voir qui emprunte.
- La logique métier reste dans les services.
- Les identités viennent uniquement du jeton.
- Le frontend masque les boutons avant tout en tenant compte des relations propriétaires/emprunteur, mais le backend impose à nouveau les autorisations.

## 3. Étapes

### Étape 1 — Étendre les statuts et les contraintes en base

- **Objectif** : représenter durablement les demandes en attente, refusées et annulées tout en conservant l’intégrité des créneaux actifs.

- **Fichiers touchés** :
  - `backend/app/models/reservation.py`
  - `backend/alembic/versions/<revision>_demande_pret.py`
  - `backend/tests/test_reservations.py`
  - `backend/tests/test_openapi.py`

- **Changements** :
  - remplacer `statut_valide` par les statuts :
    - `en_attente` ;
    - `active` ;
    - `terminee` ;
    - `annulee` ;
    - `refusee`.
  - conserver `active` comme valeur par défaut pour les réservations et créations existantes.
  - conserver `reservations_active_no_overlap`.
  - ajouter une contrainte EXCLUDE visant uniquement les demandes en attente du même objet et du même emprunteur :
    - objet identique ;
    - emprunteur identique ;
    - plages de dates en chevauchement ;
    - filtre `WHERE statut = 'en_attente'`.
  - nommer cette contrainte `reservations_pending_no_overlap`.
  - générer une migration Alembic après modification du modèle.
  - relire séparément `upgrade` et `downgrade`.
  - ne modifier aucune migration déjà appliquée.
  - conserver les données existantes sans modifier leur statut.
  - ajouter les nouveaux statuts au `Literal` du schéma de lecture.

- **Tests à écrire** :
  - `test_ac_01_9_base_accepte_plusieurs_demandes_sur_meme_creneau`
  - `test_ac_01_8_base_refuse_une_demande_attente_chevauchante_du_meme_emprunteur`
  - `test_ac_02_6_base_accepte_une_demande_apres_prise_du_creneau`
  - `test_ac_02_6_base_refuse_deux_reservations_actives_chevauchantes`

- **Critères d’acceptation couverts** : AC-01.8, AC-01.9, AC-02.6.

- **À savoir expliquer** :
  - la contrainte active continue de protéger les réservations confirmées ;
  - une seconde EXCLUDE protège uniquement les demandes du même emprunteur ;
  - plusieurs emprunteurs peuvent envoyer des demandes sur le même créneau ;
  - les statuts existants restent compatibles avec les données déjà enregistrées ;
  - une migration doit être relue avant application.

- **Vérification** :

  ```bash
  docker compose run --rm backend pytest \
    tests/test_reservations.py -k "ac_01_8 or ac_01_9 or ac_02_6 or base"
  docker compose run --rm backend pytest tests/test_openapi.py
  ```

### Étape 2 — Transformer la création en demande de prêt

- **Objectif** : créer une demande en attente tout en refusant les objets, dates, créneaux et doublons interdits.

- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/app/schemas/reservation.py`
  - `backend/tests/test_reservations.py`
  - `backend/tests/test_schemas.py`
  - `backend/tests/test_openapi.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_avis.py`
  - `backend/tests/test_items.py`

- **Changements** :
  - créer les réservations avec `statut = "en_attente"` dans `ReservationService.create`.
  - vérifier que l’objet existe.
  - vérifier que l’objet est disponible.
  - vérifier que l’utilisateur n’est pas propriétaire de l’objet.
  - conserver la validation Pydantic pour les dates inversées ou égales.
  - vérifier l’absence de chevauchement avec une réservation active.
  - vérifier l’absence de demande en attente chevauchante du même emprunteur sur le même objet.
  - gérer la nouvelle EXCLUDE dans le repository lors des erreurs d’intégrité.
  - distinguer les conflits liés aux créneaux actifs et aux demandes pendantes.
  - conserver `201` pour une création réussie.
  - conserver les réponses `401`, `404`, `409` et `422`.
  - adapter les tests existants qui supposent qu’une réservation active suit immédiatement `POST /reservations` :
    - faire créer la fixture `reservation_active` directement en base avec `statut = "active"` ;
    - adapter les tests de chevauchement, d’annulation, de clôture, d’avis et de réputation ;
    - adapter les tests qui doivent continuer à exercer `reservations_active_no_overlap` ;
    - déplacer le test de course existant sur `reservations_active_no_overlap` vers l’étape 3, au niveau de l’acceptation ;
    - modifier `backend/tests/conftest.py`, `backend/tests/test_avis.py`, `backend/tests/test_items.py` et les parties concernées de `backend/tests/test_reservations.py`.

- **Tests à écrire** :
  - `test_ac_01_1_demande_creee_en_attente_renvoie_201`
  - `test_ac_01_2_demande_sans_authentification_renvoie_401`
  - `test_ac_01_3_demande_sur_objet_inexistant_renvoie_404`
  - `test_ac_01_4_demande_sur_objet_indisponible_renvoie_409`
  - `test_ac_01_5_demande_sur_son_propre_objet_renvoie_403`
  - `test_ac_01_6_dates_fin_inferieure_ou_egale_au_debut_renvoie_422`
  - `test_ac_01_7_demande_chevauchant_reservation_active_renvoie_409`
  - `test_ac_01_8_seconde_demande_en_attente_chevauchante_renvoie_409`
  - `test_ac_01_9_demandes_de_deux_emprunteurs_sur_meme_creneau_reste_en_attente`

- **Critères d’acceptation couverts** : AC-01.1 à AC-01.9.

- **À savoir expliquer** :
  - l’emprunteur vient uniquement de `CurrentUser` ;
  - l’objet indisponible et le chevauchement actif sont des conflits métier ;
  - Pydantic valide les dates avant les règles métier ;
  - la contrainte SQL traite les créations concurrentes ;
  - une demande n’est pas une réservation active.

- **Vérification** :

  ```bash
  docker compose run --rm backend pytest \
    tests/test_reservations.py -k "ac_01"
  docker compose run --rm backend pytest tests/test_schemas.py
  docker compose run --rm backend pytest
  ```

  **Critère de fin** : la suite complète est verte après ces adaptations.

### Étape 3 — Accepter une demande

- **Objectif** : permettre au propriétaire de transformer une demande en attente en réservation active.

- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_reservations.py`
  - `backend/tests/test_openapi.py`

- **Changements** :
  - ajouter `ReservationService.accept(reservation_id, current_user)`.
  - vérifier l’existence de la demande.
  - vérifier que l’utilisateur est propriétaire de l’objet.
  - vérifier que le statut est `en_attente`.
  - vérifier l’absence de réservation active chevauchante.
  - affecter `statut = "active"` uniquement après les contrôles.
  - accepter est une mise à jour du statut, pas une insertion.
  - gérer dans le repository `IntegrityError` produit par `reservations_active_no_overlap` lors de cette mise à jour :
    - effectuer la mise à jour dans un `savepoint` ;
    - lire `exc.orig.diag.constraint_name` ;
    - traduire uniquement cette contrainte en `ConflitMetier`, puis en `409`.
  - sans ce traitement, deux acceptations simultanées peuvent produire une `500` au lieu d’un `409`.
  - ajouter `POST /reservations/{reservation_id}/accepter`.
  - documenter dans `tests/test_openapi.py` les réponses `401`, `403`, `404` et `409` de cette route.
  - répondre `200`, `401`, `403`, `404` ou `409`.

- **Tests à écrire** :
  - `test_ac_02_1_acceptation_transforme_demande_en_reservation_active`
  - `test_ac_02_2_acceptation_sans_authentification_renvoie_401`
  - `test_ac_02_3_acceptation_demande_inexistante_renvoie_404`
  - `test_ac_02_4_acceptation_par_un_non_proprietaire_renvoie_403`
  - `test_ac_02_5_acceptation_demande_deja_traitee_renvoie_409`
  - `test_ac_02_6_acceptation_sur_creneau_devenu_occupe_renvoie_409`
  - `test_ac_02_6_acceptation_concurrente_renvoie_409` avec `monkeypatch` de `has_active_overlap` pour forcer `False` avant l’acceptation simultanée

- **Critères d’acceptation couverts** : AC-02.1 à AC-02.6.

- **À savoir expliquer** :
  - l’autorisation repose sur `reservation.item.owner_id` ;
  - accepter une demande déjà acceptée, refusée ou annulée est un conflit ;
  - les deux acceptations concurrentes sont départagées par la base ;
  - la contrainte EXCLUDE représente la dernière ligne de défense ;
  - l’acceptation ne refuse pas automatiquement les demandes concurrentes.

- **Vérification** :

  ```bash
  docker compose run --rm backend pytest \
    tests/test_reservations.py -k "ac_02"
  ```

### Étape 4 — Refuser une demande

- **Objectif** : permettre au propriétaire de passer une demande en attente au statut refusée.

- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_reservations.py`
  - `backend/tests/test_openapi.py`

- **Changements** :
  - ajouter `ReservationService.reject(reservation_id, current_user)`.
  - vérifier l’existence de la demande.
  - vérifier que l’utilisateur est propriétaire de l’objet.
  - vérifier que le statut est `en_attente`.
  - affecter `statut = "refusee"` avec un changement centralisé de statut.
  - ajouter `POST /reservations/{reservation_id}/refuser`.
  - répondre `200`, `401`, `403`, `404` ou `409`.

- **Tests à écrire** :
  - `test_ac_03_1_refus_demande_attente_renvoie_statut_refusee`
  - `test_ac_03_2_refus_sans_authentification_renvoie_401`
  - `test_ac_03_3_refus_demande_inexistante_renvoie_404`
  - `test_ac_03_4_refus_par_un_non_proprietaire_renvoie_403`
  - `test_ac_03_5_refus_demande_deja_traitee_renvoie_409`
  - ajouter dans `backend/tests/test_openapi.py` les réponses `401`, `403`, `404` et `409` de `POST /reservations/{reservation_id}/refuser`

- **Critères d’acceptation couverts** : AC-03.1 à AC-03.5.

- **À savoir expliquer** :
  - seul le propriétaire peut refuser ;
  - une demande déjà refusée reste refusée ;
  - une demande acceptée ou annulée ne peut pas être refusée ;
  - aucun motif de refus n’est stocké ;
  - le statut refusée reste consultable.

- **Vérification** :

  ```bash
  docker compose run --rm backend pytest \
    tests/test_reservations.py -k "ac_03"
  ```

### Étape 5 — Retirer une demande

- **Objectif** : permettre à son emprunteur d’annuler une demande encore en attente.

- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_reservations.py`
  - `backend/tests/test_openapi.py`

- **Changements** :
  - ajouter `ReservationService.withdraw(reservation_id, current_user)`.
  - vérifier l’existence de la demande.
  - vérifier que `borrower_id` correspond à l’utilisateur courant.
  - vérifier que le statut est `en_attente`.
  - affecter `statut = "annulee"`.
  - conserver la demande en base.
  - ajouter `POST /reservations/{reservation_id}/retirer`.
  - conserver `POST /reservations/{reservation_id}/annuler` pour l’annulation d’une réservation active.
  - répondre `200`, `401`, `403`, `404` ou `409`.

- **Tests à écrire** :
  - `test_ac_04_1_retrait_demande_attente_renvoie_statut_annulee`
  - `test_ac_04_2_retrait_sans_authentification_renvoie_401`
  - `test_ac_04_3_retrait_demande_inexistante_renvoie_404`
  - `test_ac_04_4_retrait_par_un_autre_emprunteur_renvoie_403`
  - `test_ac_04_5_retrait_demande_deja_traitee_renvoie_409`
  - ajouter dans `backend/tests/test_openapi.py` les réponses `401`, `403`, `404` et `409` de `POST /reservations/{reservation_id}/retirer`

- **Critères d’acceptation couverts** : AC-04.1 à AC-04.5.

- **À savoir expliquer** :
  - retrait et annulation sont deux actions distinctes ;
  - seul l’emprunteur peut retirer ;
  - une demande retirée n’est pas supprimée ;
  - une demande active, refusée ou annulée ne peut pas être retirée ;
  - les demandes retirées restent filtrées comme données privées.

- **Vérification** :

  ```bash
  docker compose run --rm backend pytest \
    tests/test_reservations.py -k "ac_04"
  ```

### Étape 6 — Filtrer et exposer les demandes selon les droits

- **Objectif** : afficher aux bons utilisateurs les demandes privées et les créneaux réservés publics.

- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/schemas/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_reservations.py`
  - `backend/tests/test_openapi.py`

- **Changements** :
  - étendre `ReservationRead` avec :
    - `borrower_id` ;
    - `borrower_display_name : str | None`.
  - ajouter une méthode de lecture filtrée par objet.
  - pour un propriétaire :
    - retourner toutes les demandes de l’objet ;
    - inclure les statuts en attente, active, refusée, annulée et terminée ;
    - inclure le nom d’affichage de chaque emprunteur.
    - remplir `borrower_display_name` avec le nom d’affichage de l’emprunteur.
  - pour un emprunteur :
    - retourner uniquement ses demandes sur l’objet ;
    - conserver leurs statuts ;
    - mettre `borrower_display_name` à `None`.
  - pour un autre utilisateur connecté :
    - ne retourner aucune demande privée ;
    - mettre `borrower_display_name` à `None` sur toute donnée publique éventuellement visible.
  - pour un visiteur :
    - retourner uniquement les créneaux réservés actifs ;
    - ne retourner aucune demande en attente, refusée ou annulée ;
    - mettre `borrower_display_name` à `None`.
  - conserver les tests existants qui montrent ou masquent les réservations actives.
  - ne jamais recevoir une identité privée dans le corps de la requête.

- **Tests à écrire** :
  - `test_ac_05_1_proprietaire_voit_toutes_les_demandes_de_son_objet`
  - `test_ac_05_2_emprunteur_voit_uniquement_ses_demandes`
  - `test_ac_05_3_tiers_ne_voit_aucune_demande_privee`
  - `test_ac_05_4_visiteur_ne_voit_aucune_demande_seulement_creneaux_actifs`
  - `test_ac_05_5_proprietaire_recoit_nom_affichage_emprunteur`

- **Critères d’acceptation couverts** : AC-05.1 à AC-05.8.

- **À savoir expliquer** :
  - le filtre privé est effectué en base ou dans le service ;
  - le frontend ne doit pas masquer une donnée privée uniquement au rendu ;
  - le propriétaire identifie l’emprunteur par son nom d’affichage ;
  - les visiteurs voient uniquement les créneaux actifs ;
  - les boutons sont déduits du statut et des relations serveur.

- **Vérification** :

  ```bash
  docker compose run --rm backend pytest \
    tests/test_reservations.py -k "ac_05"
  ```

### Étape 7 — Adapter l’interface utilisateur

- **Objectif** : présenter clairement les demandes, leurs statuts et les actions autorisées.

- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/detail.html`

- **Changements** :
  - ajouter dans `ApiClient` :
    - `accept_reservation` ;
    - `reject_reservation` ;
    - `withdraw_reservation`.
  - remplacer le libellé « Réserver » par « Demander un prêt ».
  - remplacer le message de réservation confirmée par :
    - « Demande envoyée et en attente de réponse. »
  - afficher les statuts en français :
    - en attente ;
    - acceptée ;
    - refusée ;
    - annulée ;
    - terminée.
  - pour le propriétaire :
    - afficher le nom d’affichage de l’emprunteur ;
    - afficher Accepter et Refuser pour une demande en attente.
  - pour l’emprunteur concerné :
    - afficher Retirer ma demande pour une demande en attente.
  - retirer les boutons dès que la demande est active, refusée, annulée ou terminée.
  - conserver le bouton Annuler uniquement pour une réservation active selon les règles existantes.
  - pour les tiers et visiteurs :
    - ne pas afficher les demandes privées ;
    - conserver l’affichage des créneaux actifs.
  - afficher les réponses `401`, `403`, `404`, `409` et `422` sous forme de messages visibles.
  - ajouter les redirections de confirmation et d’erreur adaptées au nouveau cycle.

- **Critères d’acceptation couverts** : interface des AC-01.1, AC-02.1, AC-03.1, AC-04.1, AC-05.1 à AC-05.8.

- **À savoir expliquer** :
  - le frontend ne fait qu’adapter les boutons et les messages ;
  - les contrôles d’autorisation doivent rester obligatoires dans l’API ;
  - une demande acceptée devient active ;
  - un statut traité ne présente plus d’action de décision ;
  - la page doit distinguer demande, réservation active et réservation terminée.

- **Vérification** :
  - démarrer `docker compose up`.
  - effectuer les parcours décrits dans la recette manuelle.
  - vérifier les erreurs d’autorisation et les conflits depuis l’interface.
  - aucune suite Playwright n’est ajoutée dans cette étape.

### Étape 8 — Recette finale

- **Objectif** : vérifier la couverture totale, la qualité du code et les parcours utilisateur.

- **Fichiers touchés** : aucun.

- **Changements** :
  - recenser tous les tests `test_ac_<story>_<critère>_...`.
  - vérifier que chaque critère possède au moins un test.
  - appliquer les migrations sur la base locale.
  - exécuter les suites backend.
  - exécuter le lint.

- **À savoir expliquer** :
  - la trace AC → test est vérifiée avant livraison ;
  - les tests couvrent les autorisations, statuts et intégrités ;
  - Alembic doit appliquer puis annuler correctement la migration ;
  - le lint porte sur le backend et le frontend ;
  - la recette manuelle complète la validation automatisée.

- **Vérification** :

  ```bash
  docker compose run --rm migrate
  docker compose run --rm backend pytest
  grep -rn "test_ac_" backend/tests
  docker run --rm -v "$PWD":/src -w /src python:3.12-slim sh -c "pip install -q ruff==0.17.3 && ruff check backend frontend"
  ```

  Puis jouer la recette manuelle de la section 6.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_demande_creee_en_attente_renvoie_201` | 2 |
| AC-01.2 | `test_ac_01_2_demande_sans_authentification_renvoie_401` | 2 |
| AC-01.3 | `test_ac_01_3_demande_sur_objet_inexistant_renvoie_404` | 2 |
| AC-01.4 | `test_ac_01_4_demande_sur_objet_indisponible_renvoie_409` | 2 |
| AC-01.5 | `test_ac_01_5_demande_sur_son_propre_objet_renvoie_403` | 2 |
| AC-01.6 | `test_ac_01_6_dates_fin_inferieure_ou_egale_au_debut_renvoie_422` | 2 |
| AC-01.7 | `test_ac_01_7_demande_chevauchant_reservation_active_renvoie_409` | 2 |
| AC-01.8 | `test_ac_01_8_seconde_demande_en_attente_chevauchante_renvoie_409` | 1, 2 |
| AC-01.9 | `test_ac_01_9_demandes_de_deux_emprunteurs_sur_meme_creneau_reste_en_attente` | 1, 2 |
| AC-02.1 | `test_ac_02_1_acceptation_transforme_demande_en_reservation_active` | 3 |
| AC-02.2 | `test_ac_02_2_acceptation_sans_authentification_renvoie_401` | 3 |
| AC-02.3 | `test_ac_02_3_acceptation_demande_inexistante_renvoie_404` | 3 |
| AC-02.4 | `test_ac_02_4_acceptation_par_un_non_proprietaire_renvoie_403` | 3 |
| AC-02.5 | `test_ac_02_5_acceptation_demande_deja_traitee_renvoie_409` | 3 |
| AC-02.6 | `test_ac_02_6_acceptation_sur_creneau_devenu_occupe_renvoie_409` ; `test_ac_02_6_acceptation_concurrente_renvoie_409` | 1, 3 |
| AC-03.1 | `test_ac_03_1_refus_demande_attente_renvoie_statut_refusee` | 4 |
| AC-03.2 | `test_ac_03_2_refus_sans_authentification_renvoie_401` | 4 |
| AC-03.3 | `test_ac_03_3_refus_demande_inexistante_renvoie_404` | 4 |
| AC-03.4 | `test_ac_03_4_refus_par_un_non_proprietaire_renvoie_403` | 4 |
| AC-03.5 | `test_ac_03_5_refus_demande_deja_traitee_renvoie_409` | 4 |
| AC-04.1 | `test_ac_04_1_retrait_demande_attente_renvoie_statut_annulee` | 5 |
| AC-04.2 | `test_ac_04_2_retrait_sans_authentification_renvoie_401` | 5 |
| AC-04.3 | `test_ac_04_3_retrait_demande_inexistante_renvoie_404` | 5 |
| AC-04.4 | `test_ac_04_4_retrait_par_un_autre_emprunteur_renvoie_403` | 5 |
| AC-04.5 | `test_ac_04_5_retrait_demande_deja_traitee_renvoie_409` | 5 |
| AC-05.1 | `test_ac_05_1_proprietaire_voit_toutes_les_demandes_de_son_objet` | 6 |
| AC-05.2 | `test_ac_05_2_emprunteur_voit_uniquement_ses_demandes` | 6 |
| AC-05.3 | `test_ac_05_3_tiers_ne_voit_aucune_demande_privee` | 6 |
| AC-05.4 | `test_ac_05_4_visiteur_ne_voit_aucune_demande_seulement_creneaux_actifs` | 6 |
| AC-05.5 | `test_ac_05_5_proprietaire_recoit_nom_affichage_emprunteur` | 6 |
| AC-05.6 | recette manuelle | 7 |
| AC-05.7 | recette manuelle | 7 |
| AC-05.8 | recette manuelle | 7 |

## 5. Migration et retour arrière

- Une migration étend la contrainte `statut_valide` et ajoute `reservations_pending_no_overlap`.
- La contrainte active existante reste inchangée.
- Les réservations actives existantes restent actives.
- Les nouvelles demandes commencent à `en_attente`.
- La migration ajoute des données seulement lors des nouvelles actions métier.
- Une migration de retour doit :
  - supprimer `reservations_pending_no_overlap` ;
  - supprimer la contrainte étendue ;
  - convertir toutes les lignes en statut `en_attente` ou `refusee` en `annulee` ;
  - rétablir `statut_valide` avec `active`, `annulee` et `terminee`.
- Pour annuler entièrement la feature après livraison :
  - appliquer le downgrade ;
  - supprimer les routes accepter, refuser et retirer ;
  - remettre la création sur une réservation active ;
  - restaurer les anciennes interfaces ;
  - retirer les filtres et actions de demande spécifiques.
- Aucun secret n’est ajouté.
- Aucun `DOWNGRADE` ne doit supprimer silencieusement une demande ou une réservation.

## 6. Recette manuelle

1. Se déconnecter et ouvrir la page d’un objet.
2. Vérifier qu’aucune demande privée n’apparaît.
3. Vérifier que les créneaux actifs sont visibles.
4. Se connecter comme emprunteur.
5. Envoyer une demande sur un objet disponible ne lui appartenant pas.
6. Vérifier le message « Demande envoyée et en attente de réponse ».
7. Vérifier que la demande apparaît en attente.
8. Retirer cette demande et vérifier qu’elle reste consultable avec le statut annulée.
9. Envoyer une seconde demande puis tenter d’en envoyer une autre chevauchante.
10. Vérifier que la seconde demande chevauchante est refusée.
11. Envoyer plusieurs demandes sur le même créneau depuis plusieurs emprunteurs.
12. Vérifier que toutes restent en attente.
13. Se connecter comme propriétaire.
14. Vérifier que le nom d’affichage de chaque emprunteur est visible.
15. Accepter une demande disponible.
16. Vérifier que son créneau devient actif.
17. Refuser une autre demande en attente.
18. Vérifier que les boutons Accepter et Refuser disparaissent après réponse.
19. Se connecter comme emprunteur concerné.
20. Vérifier que Retirer ma demande apparaît uniquement pour une demande en attente.
21. Se connecter comme un tiers.
22. Vérifier qu’aucune demande privée n’est visible.
23. Tenter d’accepter, refuser ou retirer une demande sans droit.
24. Vérifier les réponses `403`, `404`, `409` ou `401` selon le cas.
25. Tenter d’accepter une demande dont le créneau est déjà actif.
26. Vérifier que l’acceptation est refusée sans créer de doublon actif.
