# Prompts, feature demande de prêt

Prompts donnés à GitHub Copilot (mode Agent), copiés tels quels. Réponses préparées avec l'aide
de Claude.

## Fiche feature, avec le skill fiche-feature

```text
/fiche-feature Nouvelle feature « demande de prêt », à ranger dans docs/features/demande-pret/. Voici l'intuition de départ :

« Aujourd'hui, n'importe quel utilisateur connecté peut réserver le matériel d'un autre, et la réservation est immédiatement active. Plusieurs prêteurs disent qu'ils ne savent pas à qui ils prêtent avant que ce soit fait, et que certains hésitent à publier du matériel de valeur pour cette raison. »
```

Le skill a posé deux séries de questions (problème, rôles, refus, hors périmètre, puis visibilité,
retrait et boutons). Mes choix : une demande est une réservation en attente, le retrait la passe à
« annulée » sans la supprimer, les demandes ne sont visibles que par le propriétaire et
l'emprunteur concerné, plusieurs demandes en attente peuvent viser le même créneau et c'est à
l'acceptation que la base vérifie qu'il est libre.

## Plan d'implémentation

Mode Plan de Copilot avec le fichier du planificateur comme consignes, puis plan écrit en mode
Interactive.

```text
Joue le rôle de l'agent défini dans .github/agents/planificateur.agent.md et suis ses instructions à la lettre : tu ne modifies aucun fichier.

La fiche validée est docs/features/demande-pret/fiche.md. Le modèle à remplir est docs/templates/plan-implementation.md. Respecte les conventions de AGENTS.md (nommage test_ac_<story>_<critère>_..., commandes depuis le conteneur backend avec tests/... et non backend/tests/...). Inspire-toi du plan déjà livré docs/features/avis/plan.md pour la forme.

Rends le plan complet dans ta réponse, en Markdown, prêt à être enregistré dans docs/features/demande-pret/plan.md.
```

```text
Écris le plan que tu viens de proposer, tel quel et en entier, dans docs/features/demande-pret/plan.md. Ne modifie aucun autre fichier et n'implémente rien.
```

Itération après ma relecture (12 remarques) :

```text
Relecture du plan par Rémy. Corrige docs/features/demande-pret/plan.md avec ces remarques, sans modifier aucun autre fichier :

1. Remets le statut à « brouillon » : c'est moi qui valide.
2. Étape 2 : passer la création en en_attente casse tous les tests qui supposent une réservation active après POST /reservations (fixture reservation_active de tests/conftest.py, chevauchements de la séance 4, annulation, clôture, avis, réputation, test de course sur EXCLUDE). Ajoute à l'étape 2 : tests/conftest.py (la fixture reservation_active passe la réservation à active directement en base), tests/test_avis.py, tests/test_items.py, et l'adaptation des tests existants de test_reservations.py. Le test de course existant sur reservations_active_no_overlap est déplacé vers l'acceptation à l'étape 3. Critère de fin de l'étape 2 : la suite complète est verte.
3. Étape 3 : accepter est une mise à jour du statut, pas une insertion. La traduction de IntegrityError en 409 (savepoint, constraint_name) doit aussi couvrir ce changement de statut, sinon deux acceptations simultanées donnent une 500. Ajoute le test test_ac_02_6_acceptation_concurrente_renvoie_409 (monkeypatch de has_active_overlap qui renvoie False).
4. AC-05.6, AC-05.7 et AC-05.8 portent sur des boutons et un message du frontend, qui n'a pas de tests automatisés. Retire ces trois faux tests backend. Dans le tableau de traçabilité, mets « recette manuelle, étape 7 » pour ces trois critères. Garde pour AC-05.5 un test backend qui vérifie seulement que le nom d'affichage de l'emprunteur est fourni au propriétaire.
5. Étape 1 : retire test_openapi_documente_accepter_refuser_retirer. Les routes n'existent pas encore. Chaque étape 3, 4 et 5 ajoute son propre cas dans tests/test_openapi.py.
6. Downgrade tranché : convertir en_attente et refusee en annulee, puis rétablir statut_valide d'origine, sans supprimer aucune ligne.
7. Étape 6 tranchée : GET /reservations devient accessible sans jeton. Un visiteur ou un tiers ne reçoit que les réservations actives.
8. Le nom d'affichage de l'emprunteur n'est rempli que pour le propriétaire de l'objet (champ borrower_display_name à None pour les autres). Personne d'autre ne doit voir qui emprunte.
9. Étape 7 : retire « éventuellement list.html », c'est hors périmètre.
10. Noms de tests sans accents (traitee, privee, envoyee) et corrige « creaneaux ».
11. Corrige la décision : « Un même emprunteur ne peut pas avoir deux demandes en attente qui se chevauchent sur le même objet. »
12. Précise que l'annulation existante (POST /annuler et PATCH) ne s'applique toujours qu'aux réservations actives, et que retirer est la seule action sur une demande en attente côté emprunteur.
```

## Étape 1 du plan : statuts et contrainte des demandes en attente

Mode Interactive, nouvelle session.

```text
Implémente uniquement l'étape 1 de docs/features/demande-pret/plan.md.
Lis d'abord AGENTS.md, docs/features/demande-pret/fiche.md et docs/features/demande-pret/plan.md.
Ne modifie que les fichiers listés dans l'étape 1.
Génère la migration avec la commande alembic d'AGENTS.md, puis complète-la à la main : autogenerate ne voit ni le changement du CHECK statut_valide ni les contraintes EXCLUDE.
Mets aussi la nouvelle contrainte dans le modèle, pour que alembic check passe.
Montre-moi upgrade() et downgrade() en entier, puis arrête-toi. N'applique pas la migration avant ma validation.
Ne lance ni git commit ni git push.
```

Copilot a laissé le Literal du schéma de lecture intact, car backend/app/schemas/reservation.py n'était pas dans les fichiers de l'étape 1. Corrigé à la main, sans nouveau prompt.

## Étape 2 du plan, temps 1 : la création produit une demande en attente

Même session que l'étape 1. Étape découpée en deux temps à ma demande : voir ce qui casse avant toute correction, pour que l'agent n'affaiblisse pas des tests pour les faire passer.

```text
Implémente uniquement l'étape 2 de docs/features/demande-pret/plan.md, en deux temps.

Temps 1 : modifie le code (repository, service, router, schéma) pour que POST /reservations crée une demande en_attente, avec toutes les vérifications de l'étape. Ajoute les 9 tests test_ac_01_1 à test_ac_01_9 de l'étape. Lance ensuite la suite complète et arrête-toi : donne-moi la liste des tests existants qui échouent, avec pour chacun la raison en une ligne. Ne corrige encore aucun test existant.

Règles :
- L'emprunteur vient uniquement de CurrentUser.
- Erreur de contrainte : suis la convention de AGENTS.md. reservations_active_no_overlap et reservations_pending_no_overlap ont chacune leur message de conflit.
- Garde une vérification en Python avant l'insertion, pour les réservations actives comme pour les demandes en attente du même emprunteur. La contrainte en base ne sert que pour les créations simultanées.
- Ne touche qu'aux fichiers listés dans l'étape 2.
- Ne lance ni git commit ni git push.
```

Résultat : 19 échecs et 26 erreurs listés, aucun test existant corrigé. La liste a montré que l'ancienne fixture faisait réserver Alice sur son propre objet, d'où les règles 1 à 3 du temps 2.

## Étape 2 du plan, temps 2 : adaptation des tests existants

```text
Temps 2 de l'étape 2 : adapte les tests existants qui échouent. Règles :

1. Fixture reservation_active (tests/conftest.py) : crée la réservation directement en base avec statut active, sur item_velo (objet d'Alice), avec Bob comme emprunteur. Elle renvoie un dictionnaire de la même forme que la réponse de l'API.
2. Ajoute dans tests/conftest.py une fixture client_charlie, connectée en third_user, pour jouer le tiers.
3. Matrices et tests d'annulation : propriétaire (Alice) 200, emprunteur (Bob) 200, tiers (Charlie) 403, sans jeton 401. L'ancienne fixture faisait réserver Alice sur son propre objet, donc la matrice ne distinguait pas propriétaire et emprunteur.
4. Matrice de création : Alice sur son propre objet attend maintenant 403 (AC-01.5), Bob 201. test_creer_reservation_renvoie_201_avec_statut_active fait doublon avec test_ac_01_1 : supprime-le et dis-le.
5. Helpers de test_avis.py : la réservation à clôturer ou à annuler est créée active directement en base, avec Bob comme emprunteur. On ne passe plus par POST /reservations.
6. Ne change pas l'intention d'un test. Ne modifie une assertion que si elle supposait qu'un POST /reservations donne une réservation active, ou qu'Alice pouvait réserver son propre objet. Pour chaque modification, donne une ligne de justification.
7. test_course_sur_la_contrainte_exclude_renvoie_409 ne peut plus passer par POST : remplace-le par test_ac_01_8_course_simulee_renvoie_409, une course sur reservations_pending_no_overlap (même emprunteur, vérification Python des demandes en attente neutralisée par monkeypatch, 409 attendu). La course sur reservations_active_no_overlap reviendra à l'étape 3, sur l'acceptation.
8. Ne modifie aucun fichier de backend/app.

À la fin, donne le nombre de tests avant et après, la liste des tests supprimés ou ajoutés, puis lance la suite complète et la commande de lint d'AGENTS.md.
Ne lance ni git commit ni git push.
```

## Étape 3 du plan : accepter une demande

Nouvelle session, mode Interactive.

```text
Implémente uniquement l'étape 3 de docs/features/demande-pret/plan.md (accepter une demande).
Lis d'abord AGENTS.md, docs/features/demande-pret/fiche.md et l'étape 3 du plan.
Ne touche qu'aux fichiers listés dans l'étape 3.

Points précis :
- Ordre des vérifications : 404, puis 403 (reservation.item.owner_id), puis 409 (statut différent de en_attente, puis créneau déjà pris par une réservation active).
- Le passage à active se fait dans le repository, dans un begin_nested(). Le changement de statut doit être fait à l'intérieur du bloc with, avant le flush : si on modifie l'objet avant d'ouvrir le savepoint, l'erreur part au moment où le savepoint s'ouvre, hors du try.
- Traduction de l'erreur : convention de AGENTS.md, seulement pour reservations_active_no_overlap.
- test_ac_02_6_acceptation_concurrente_renvoie_409 : une réservation active existe déjà sur le créneau, has_active_overlap est neutralisé par monkeypatch, l'acceptation renvoie 409 avec le message de conflit, et la demande est toujours en_attente après coup.

À la fin, lance la suite complète et la commande de lint d'AGENTS.md. Ne modifie pas les fichiers de docs/. Ne lance ni git commit ni git push.
```

Deux tests complétés à la main après la relecture, sans nouveau prompt.

## Étape 4 du plan : refuser une demande

Même session que l'étape 3. Les cas oubliés à l'étape 3 sont demandés dès le prompt.

```text
Implémente uniquement l'étape 4 de docs/features/demande-pret/plan.md (refuser une demande).
Ne touche qu'aux fichiers listés dans l'étape 4.

Points précis :
- Même ordre que pour accept : 404, puis 403 (reservation.item.owner_id), puis 409 si le statut n'est pas en_attente.
- Le passage à refusee réutilise update_status du repository, pas de nouvelle méthode.
- test_ac_03_4 vérifie deux cas : un tiers et l'emprunteur lui-même reçoivent 403.
- test_ac_03_5 est paramétré sur active, refusee et annulee.
- test_ac_03_1 vérifie aussi en base que la demande est refusee et qu'elle existe toujours.

À la fin, lance la suite complète et la commande de lint d'AGENTS.md. Ne modifie pas les fichiers de docs/. Ne lance ni git commit ni git push.
```

## Étape 5 du plan : retirer une demande

Même session.

```text
Implémente uniquement l'étape 5 de docs/features/demande-pret/plan.md (retirer une demande).
Ne touche qu'aux fichiers listés dans l'étape 5.

Points précis :
- Ordre : 404, puis 403 si l'utilisateur n'est pas l'emprunteur (reservation.borrower_id), puis 409 si le statut n'est pas en_attente.
- Le passage à annulee réutilise update_status. La demande n'est jamais supprimée.
- test_ac_04_4 vérifie deux cas : un tiers et le propriétaire de l'objet reçoivent 403.
- test_ac_04_5 est paramétré sur active, refusee et annulee.
- test_ac_04_1 vérifie en base, avec db.refresh, que la demande existe toujours au statut annulee.
- Ajoute test_annuler_une_demande_en_attente_renvoie_409 : POST /annuler sur une demande en_attente renvoie 409, car l'annulation ne concerne que les réservations actives et le retrait est l'action dédiée aux demandes.

À la fin, lance la suite complète et la commande de lint d'AGENTS.md. Ne modifie pas les fichiers de docs/. Ne lance ni git commit ni git push.
```
