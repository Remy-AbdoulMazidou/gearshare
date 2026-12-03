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
