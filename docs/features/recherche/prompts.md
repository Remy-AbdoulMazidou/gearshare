# Prompts, feature recherche et filtres des objets

Prompts donnés à Claude Code (Opus 5.5), copiés tels quels. Choix faits par moi.

## Fiche feature, avec le skill fiche-feature

```text
Interdit : git push, git commit, git reset, git checkout, rm -rf, docker compose down. Si une de ces commandes te semble nécessaire, arrête-toi et demande-moi.

Nouvelle feature « recherche et filtres des objets », à ranger dans docs/features/recherche/. Le préfixe des noms de tests sera recherche.

Applique la méthode du skill .github/skills/fiche-feature/SKILL.md : lis-le en entier et suis-le à la lettre (questions par séries, fiche au statut brouillon, colonne Décision laissée vide). Ne code rien et ne lance aucune commande git.

Intuition de départ :
« La page Objets n'affiche que les 20 premiers objets, sans recherche ni pagination. Pour trouver une perceuse, il faut parcourir la liste. L'API a déjà un paramètre q, mais il ne cherche que dans le titre et dépend des accents : à la séance 3, ILIKE '%velo%' ne trouvait pas « Vélo de ville » (tp-db/sql/requetes.sql, requête 2). Et une recherche avec un joker en tête lisait toute la table au lieu d'utiliser l'index (tp-db/MESURES.md). »
```

Le skill a posé trois séries de questions : le problème et les utilisateurs, les cas de refus,
puis le périmètre, le tri, la taille de page et la métrique. Mes choix :

- Champs : titre et description, pas le nom du propriétaire.
- Tolérance : accents et casse ignorés (unaccent), pas de recherche floue. La recherche doit utiliser un index trigramme (pg_trgm) pour qu'un motif avec joker en tête ne lise plus toute la table.
- Filtres : disponibilité et tarif maximum. Pagination avec numéro de page et total. Recherche et filtres dans l'URL. % et _ cherchés tels quels.
- Accès : public, comme la liste actuelle.
- Refus : texte de moins de 3 caractères ou de plus de 100, tarif maximum ou numéro de page invalide, avec message. Page au-delà de la dernière : liste vide et total.
- Hors périmètre : disponibilité sur des dates, catégories, recherche floue, autocomplétion.
- Tri : plus récents d'abord, par id décroissant (unique, donc aucun objet ne saute ni ne se répète d'une page à l'autre). 20 objets par page.
- Métrique : EXPLAIN ANALYZE sur environ 200 000 objets avant et après l'index, même protocole que tp-db/MESURES.md, requête de total comprise. Côté fonctionnel, « velo » trouve « Vélo de ville ».

Report des traces à la validation de la fiche :

```text
Ne touche pas encore à prompts.md, SUIVI.md et journal.md. Le skill limite la phase fiche à la fiche. Tu les mettras à jour quand j'aurai validé la fiche, avant le commit, et le journal dira que la fiche a été faite avec Claude Code.
```

Itération après mes décisions (section 7) et mes réponses aux questions ouvertes (section 9) :

```text
J'ai rempli la colonne Décision et répondu aux questions de la section 9. Relis-les et mets le reste de la fiche en cohérence, sans toucher à la colonne Décision ni à la section 9 : la ligne API de 6.1 (skip et limit conservés, total dans X-Total-Count, page validée par le frontend), les risques de 6.2, le hors périmètre (recherche mot par mot), le MVP de la section 8 (US-02 incluse) et la taille si elle change. Laisse le statut à brouillon. Montre-moi ensuite le git diff du fichier.
```

Validation et traces :

```text
J'ai corrigé la raison de la dernière ligne de la section 7 (test EXPLAIN qui vérifie l'usage de l'index) et passé la fiche au statut validée. Mets à jour la 6.2 pour qu'elle reprenne cette protection. Puis mets à jour les traces comme le demande AGENTS.md : prompts.md, journal.md et SUIVI.md pour la phase fiche de la feature recherche. Le journal dit clairement que la fiche a été rédigée avec Claude Code à partir de mes réponses de cadrage, et que les décisions de la section 7 sont les miennes. Ne lance aucune commande git. Dis-moi ensuite quels fichiers tu as modifiés.
```
