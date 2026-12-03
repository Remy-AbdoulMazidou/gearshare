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
