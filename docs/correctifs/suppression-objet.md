# Correctif : suppression d'un objet qui a des réservations

## Le problème

Trouvé pendant l'audit final du dépôt, avec l'aide de Claude (chat). Vérifié par l'API : Alice
supprime un objet qui a une réservation acceptée de Bob, elle reçoit 204, et la réservation de Bob
disparaît (`ON DELETE CASCADE` de `reservations.item_id`). Les avis liés aux réservations partent
aussi : un prêteur pouvait supprimer un objet mal noté pour nettoyer sa réputation. C'est le même
risque que celui vu à la séance 3 (supprimer un compte effaçait l'historique des autres).

## La correction

`DELETE /items/{id}` renvoie 409 si l'objet a au moins une réservation, quel que soit son statut,
avec le conseil de le rendre indisponible. Ordre des contrôles : 404, 403, puis 409. La vérification
est une requête `EXISTS` dans le repository. Le 409 est documenté dans OpenAPI. Un objet sans
réservation se supprime toujours (204).

Code et tests écrits par GitHub Copilot (mode Agent), relus par moi.

```text
Correctif hors feature. Lis d'abord AGENTS.md.

Problème constaté : DELETE /items/{item_id} supprime l'objet même s'il a des réservations, et la cascade en base efface ses réservations et ses avis. J'ai vérifié : un objet avec une réservation acceptée de Bob est supprimé (204) et la réservation de Bob disparaît. Un prêteur pourrait aussi supprimer un objet mal noté pour effacer ses avis et nettoyer sa réputation.

Correction attendue :
- ItemService.delete refuse la suppression avec ConflitMetier (409) si l'objet a au moins une réservation, quel que soit son statut. Message : « L'objet {item_id} a des réservations : rendez-le indisponible plutôt que de le supprimer. »
- Ordre des vérifications : 404, puis 403, puis 409.
- La vérification passe par une méthode du repository (requête EXISTS), pas par le chargement de toutes les réservations en Python.
- Ajoute ERREUR_409 aux responses de la route DELETE et le code 409 dans le cas correspondant de tests/test_openapi.py.
- Tests dans tests/test_items.py : le propriétaire qui supprime un objet avec une réservation active reçoit 409 et la réservation existe toujours ; même chose avec une réservation terminée qui a un avis, l'avis existe toujours ; un tiers reçoit toujours 403 avant le 409 ; la suppression d'un objet sans réservation renvoie toujours 204.
- Si un test existant attend la suppression en cascade, ne le modifie pas : arrête-toi et dis-le-moi.

Ne touche qu'aux fichiers nécessaires (service, repository et router des items, tests). Ne modifie pas les fichiers de docs/. Lance la suite complète et la commande de lint d'AGENTS.md. Ne lance ni git commit ni git push.
```

## Vérifications

- 215 tests verts, lint propre.
- Mutation : vérification des réservations retirée du service, les deux tests du 409 échouent.

## Revue Copilot de la PR : la course

Revue Copilot en niveau Lite, deux remarques « High » justes : entre la vérification EXISTS et le
DELETE, une autre requête peut créer une réservation, et la cascade l'efface quand même. Même
leçon que la contrainte EXCLUDE de la feature 01 : un contrôle en Python ne suffit pas, la base doit
avoir le dernier mot. Une remarque « Low » écartée : la convention test_<feature>_ac_... relie un
test à un critère d'une fiche, et un correctif n'en a pas.

```text
Revue de la PR par Copilot, deux remarques justes : entre has_reservations et le DELETE, une réservation peut être créée par une autre requête, et la cascade l'efface quand même. Corrige comme pour la contrainte EXCLUDE de la feature 01 : la base a le dernier mot.

1. Modèle : la clé étrangère reservations.item_id passe de ondelete="CASCADE" à ondelete="RESTRICT".
2. Nouvelle migration (commande d'AGENTS.md) : supprime reservations_item_id_fkey et la recrée en ON DELETE RESTRICT. Le downgrade la remet en CASCADE. Relis le fichier généré et montre-le-moi avant de l'appliquer. Ne modifie aucune migration existante.
3. ItemRepository.delete : suppression dans un begin_nested(). Si IntegrityError avec exc.orig.diag.constraint_name == "reservations_item_id_fkey", lève ConflitMetier avec le même message que le service. Convention d'AGENTS.md, pas de getattr en cascade.
4. Garde la vérification has_reservations dans le service : elle donne le message dans le cas normal, la contrainte ne sert que pour la course.
5. Ajoute test_suppression_concurrente_renvoie_409 dans tests/test_items.py : une réservation existe, has_reservations est neutralisé par monkeypatch, DELETE renvoie 409 et la réservation existe toujours.
6. Si des tests existants supposent la cascade items → réservations (par exemple pour supprimer un utilisateur), arrête-toi et dis-le-moi.

Les noms des tests restent tels quels : la convention test_<feature>_ac_... vaut pour les critères d'une fiche, pas pour un correctif.

Lance la suite complète et le lint d'AGENTS.md. Ne modifie pas les fichiers de docs/. Ne lance ni git commit ni git push.
```

Ce que l'agent a fait en plus, à raison : le modèle Item avait `cascade="all, delete-orphan"` sur ses
réservations. SQLAlchemy aurait supprimé les réservations lui-même avant l'objet, et la contrainte
RESTRICT n'aurait jamais rien vu. Remplacé par `passive_deletes="all"`, qui laisse la base décider.

Migration `3d33d5a80723` relue avant application, puis vérifiée par moi : contrainte en
`ON DELETE RESTRICT`, downgrade qui la remet en `CASCADE` sans perte de données, upgrade, et
`alembic check` sans opération. 216 tests, lint propre.

Mutations :
- traduction de l'erreur retirée du repository : seul test_suppression_concurrente_renvoie_409 échoue, sur une IntegrityError brute (500 en production) ;
- cascade ORM remise sur Item.reservations : seul test_suppression_concurrente_renvoie_409 échoue, la suppression réussit et efface la réservation.
