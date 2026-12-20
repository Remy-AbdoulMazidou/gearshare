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

Correction après ma relecture des « À savoir expliquer » :

```text
Ton point 1 est inexact : le test EXPLAIN dans la base de test vérifie que la requête et conftest.py utilisent la même expression, pas que conftest.py et la migration sont identiques. C'est l'EXPLAIN refait sur la base migrée lors des mesures qui couvre la migration. Vérifie que la 6.2 et le journal le disent ainsi, corrige-les sinon, sans rien toucher d'autre. Ne lance aucune commande git.
```

## Plan d'implémentation

Même conversation, Claude Code (Opus 5.5), avec les consignes de .github/agents/planificateur.agent.md.

```text
Phase plan de la feature recherche. Lis la fiche validée docs/features/recherche/fiche.md, AGENTS.md et les consignes de l'agent planificateur du dépôt, et suis-les comme pour les features précédentes. Prends le plan d'une feature précédente dans docs/features/ comme modèle de forme.

Écris docs/features/recherche/plan.md : des étapes courtes, chacune livrable et vérifiable seule, avec les fichiers touchés, les tests à écrire (nommés test_recherche_ac_<story>_<critère>_... pour les critères de la fiche) et la commande qui vérifie l'étape. Ordre attendu : migration et base de test d'abord, puis repository et service, puis API, puis frontend, puis la mesure sur 200 000 objets.

N'écris aucun code. Si une décision manque dans la fiche, pose-moi la question au lieu de la trancher. Ne lance aucune commande git.
```

Claude Code a posé quatre questions avant d'écrire le plan. Mes arbitrages :

- Index : déclaré dans le modèle Item et écrit à la main dans la migration, comme la contrainte EXCLUDE de Reservation. conftest.py ne crée que les extensions et la fonction, avant create_all. Je mets moi-même à jour ma décision de la section 7. Si alembic check signale une fausse différence sur l'expression de l'index, l'agent s'arrête et me demande.
- Tests de tri : les deux tests existants qui supposent l'ordre croissant gardent leur nom, et leurs attentes passent à l'ordre décroissant.
- Base de mesure : gearshare_mesure dans le conteneur db existant, migrations appliquées par le service migrate, remplissage par un script SQL versionné avec generate_series, comme au TP de la séance 3. Le script crée d'abord quelques utilisateurs propriétaires, puis des titres et descriptions variés avec des accents. Il place un terme rare dans une poignée d'objets seulement, et un terme fréquent dans presque tous, pour que les deux cas de la métrique aient un sens.
- Mesures : lancées par moi, résultats notés dans docs/features/recherche/MESURES.md.

Itération après ma relecture du plan :

```text
J'ai mis à jour mes décisions de la section 7 (ordre de GET /items, index dans le modèle). Fais maintenant ces changements, sans toucher à la section 7 ni à la section 9 :
1. Fiche, 6.2 : ajoute que le tri par id décroissant change l'ordre de GET /items et oblige à adapter deux tests existants.
2. Plan, étape 7 : chaque requête est lancée plusieurs fois et on note la médiane, si le protocole de tp-db/MESURES.md ne le prévoit pas déjà.
3. Plan, étape 8 : ajoute la mise à jour du README (tableau des features), de backend/README.md si l'API y est décrite, et de docs/README.md pour les nouveaux fichiers.
4. Puis mets à jour prompts.md, journal.md et SUIVI.md pour la phase plan. Le journal dit que le plan a été rédigé par Claude Code, et que les quatre arbitrages (index, tests de tri, base de mesure, mesures) sont les miens.
Laisse le plan au statut brouillon, je le validerai moi-même. Ne lance aucune commande git.
```

Plan validé par moi.

## Étape 1

```text
Étape 1 du plan validé docs/features/recherche/plan.md, et seulement l'étape 1. Suis-la exactement : migration écrite à la main, index dans le modèle Item, extensions et fonction dans conftest.py avant create_all. Lance ensuite toutes les vérifications prévues par l'étape (upgrade, downgrade, upgrade, alembic check, lint et toute la suite de tests) et montre-moi leurs sorties. Si alembic check signale une différence sur l'expression de l'index, arrête-toi et demande-moi. Ne modifie aucune migration déjà appliquée. Mets à jour journal.md avec une ligne « Vérifié » qui reprend les résultats réels, et prompts.md avec ce prompt. Ne passe pas à l'étape 2 et ne lance aucune commande git.
```

alembic check a signalé une différence sur l'expression de l'index. Claude Code s'est arrêté et m'a demandé. Mes choix :

- D'abord un seul essai d'alignement de l'expression du modèle sur la forme stockée par PostgreSQL, puis retour vers moi en cas d'échec.
- Après l'échec de l'essai : exclusion ciblée de ce seul index dans backend/alembic/env.py (include_object).

## Étape 2

```text
Étape 2 du plan, et seulement l'étape 2. Définis l'expression de recherche une seule fois en Python, dans models/item.py, et utilise-la à la fois dans l'Index et dans le repository, pour que la requête et l'index ne puissent pas diverger. Le test EXPLAIN porte sur la requête réellement émise par le repository, avec SET LOCAL enable_seqscan = off. Écris d'abord les tests des critères concernés, vérifie qu'ils échouent, puis le code. Lance le lint et toute la suite, et montre-moi les sorties. Mets à jour journal.md avec une ligne « Vérifié » et prompts.md. Les commandes git en lecture seule (status, diff, log) sont autorisées. Aucune autre commande git. Ne passe pas à l'étape 3.
```

## Étape 3

```text
Étape 3 du plan, et seulement l'étape 3. Construis les conditions de filtre (texte, disponibilité, tarif maximum) à un seul endroit, et utilise-les à la fois pour la requête de la page et pour le COUNT(*), pour que le total ne puisse pas diverger de la liste. Le COUNT(*) ne porte ni tri, ni skip, ni limit, ni selectinload. Adapte les attentes des deux tests de tri existants à l'ordre décroissant, sans changer leur nom ni leur intention. Ajoute un test qui vérifie que le total reste correct quand skip dépasse le dernier résultat (AC-03.5). Écris d'abord les tests, vérifie qu'ils échouent, puis le code. Lance le lint et toute la suite, et montre-moi les sorties. Mets à jour journal.md avec une ligne « Vérifié » et prompts.md. Si tu fais des mutations, garde une copie du fichier avant, et vérifie avec git diff qu'il ne reste rien après. Commandes git en lecture seule seulement. Ne passe pas à l'étape 4.
```

## Étape 4

```text
Reprise de la feature recherche, sur la branche feature/recherche. Lis AGENTS.md, docs/suivi/SUIVI.md, la fin de docs/suivi/journal.md, la fiche et le plan validés dans docs/features/recherche/. Les étapes 1 à 3 sont faites et commitées (7576f8c).

Interdit : git push, git commit, git reset, git checkout, git stash, rm -rf, docker compose down. Les commandes git en lecture seule (status, diff, log) sont autorisées. Si une commande interdite te semble nécessaire, arrête-toi et demande-moi.

Fais l'étape 4 du plan, et seulement l'étape 4. Écris d'abord les tests prévus, vérifie qu'ils échouent pour la bonne raison, puis le code. Les messages d'erreur sont en français. Le test existant test_lister_items_avec_parametres_invalides_renvoie_422 doit passer sans modification. Lance ensuite le lint, toute la suite et alembic check, et montre-moi les sorties. Si tu fais des mutations, garde une copie du fichier avant, puis vérifie avec git diff qu'il ne reste rien. Mets à jour journal.md avec une ligne « Vérifié » qui reprend les résultats réels, et prompts.md avec ce prompt. Ne passe pas à l'étape 5.
```

Décision après l'étape 4 :

```text
Laisse skip et limit avec les messages de Pydantic : le frontend les calcule lui-même, un utilisateur ne peut pas les voir, et la fiche ne vise que q, tarif_max et la page. Note-le en une ligne dans l'entrée étape 4 du journal. Ne touche à rien d'autre.
```

## Étape 5

```text
Étape 5 du plan, et seulement l'étape 5. Un cas limite que le plan oublie : avec un total de 0, le nombre de pages vaut 1 et pas 0, pour ne jamais afficher « page 1 sur 0 ». Le lien « Revenir à la première page » n'apparaît que si la page demandée dépasse la dernière.

Ne redémarre pas les conteneurs. Si un redémarrage est nécessaire, arrête-toi et demande-moi. Quand le code est prêt, vérifie avec curl sur le frontend ces cas, et montre-moi pour chacun le code HTTP et le passage utile du HTML : page sans critère, q=velo, q=ve (message 3 caractères et saisie conservée), tarif_max=abc, page=0, page=abc, page=999, et une recherche sans résultat. Vérifie aussi qu'un q contenant <script> est affiché échappé. Lance le lint et toute la suite backend. Mets à jour journal.md avec une ligne « Vérifié » et prompts.md avec ce prompt. Ne passe pas à l'étape 6.
```

## Correctif : skip au-delà de la limite de PostgreSQL

Défaut trouvé par Claude Code pendant la vérification de l'étape 5, antérieur à la feature. Correction séparée de l'étape 5, sur ma décision.

```text
Corrige le défaut du 500 avant l'étape 6, comme un correctif séparé de l'étape 5.
Backend : borne skip dans ItemsQuery à la limite de PostgreSQL, 2**63 - 1, dans une constante nommée. Ajoute un test qui montre qu'au-delà l'API répond 422 et non 500.
Frontend : si le skip calculé dépasse cette limite, appelle l'API avec la limite. La page s'affiche alors comme une page au-delà de la dernière (liste vide, total, lien de retour), sans nouveau message. La constante du frontend porte un commentaire qui renvoie à celle du backend.
Vérifie avec curl page=99999999999999999999 sur le frontend et skip=99999999999999999999 sur l'API. Lance le lint et toute la suite. Dans journal.md, une entrée à part qui dit que le défaut existait avant la feature, a été trouvé par Claude Code à l'étape 5, et que la correction est ma décision. Mets à jour prompts.md. Ne passe pas à l'étape 6.
```

## Correctif : virgule dans le tarif maximum

Défaut trouvé par moi à la relecture de l'étape 5. Correction séparée de l'étape 6.

```text
Petit correctif avant l'étape 6, séparé d'elle. Sur un clavier français, le champ tarif propose la virgule : « 7,5 » est aujourd'hui refusé alors que c'est un nombre en français. Dans le frontend seulement, remplace la virgule par un point avant d'envoyer tarif_max à l'API, et réaffiche la saisie telle que l'utilisateur l'a tapée. Vérifie avec curl : tarif_max=7,5 filtre bien comme 7.5, tarif_max=abc reste refusé avec le message de la fiche, et les liens de pagination gardent la saisie. Lance le lint. Ajoute une entrée « Correctif : virgule dans le tarif maximum » dans journal.md : défaut trouvé à la relecture de l'étape 5, correction décidée par moi. Mets à jour prompts.md. Ne passe pas à l'étape 6.
```

## Étape 6

```text
D'abord, dans l'entrée « Correctif : virgule dans le tarif maximum » de journal.md, remplace « trouvé par Rémy » par « trouvé par Rémy à la relecture de l'étape 5, faite avec l'aide de Claude (chat) ».

Ensuite, étape 6 du plan, et seulement l'étape 6. Pour les commandes de vérification, prends l'utilisateur et le mot de passe réels dans .env, sans jamais afficher le mot de passe. Les requêtes de requetes.sql sont copiées du SQL réellement émis par le repository, paramètres remplacés par des valeurs littérales. Le fichier ne contient aucun résultat de mesure : c'est moi qui lance les mesures à l'étape 7. Ne touche ni à tp-db/, ni aux bases gearshare et gearshare_test. Montre-moi le nombre d'objets, le nombre d'objets contenant « théodolite », et la part d'objets contenant « bon état ». Mets à jour journal.md avec une ligne « Vérifié » et prompts.md. Ne passe pas à l'étape 7.
```

## Étape 7

Mesures lancées par moi dans psql le 19/12, MESURES.md mis en forme avec l'aide de Claude (chat). Pas de prompt à l'agent pour cette étape.

## Étape 8

```text
Étape 8 du plan, sans la recette manuelle, que je fais moi-même. Mets à jour README.md et docs/README.md comme le prévoit le plan, avec le nombre de tests réellement obtenu. Ajoute dans journal.md une entrée « étape 7 » : mesures lancées par moi dans psql le 19/12, MESURES.md mis en forme avec l'aide de Claude (chat), et résume les résultats (theodolite environ 2 400 et 2 900 fois plus rapide, etat sans gain avec la limite connue sur le total). Lance les vérifications globales du plan (suite complète, ruff 0.17.3 sur backend et frontend, alembic check), sans redémarrer les conteneurs, et montre-moi les sorties. Contrôle que chaque critère de la fiche a un test ou une étape de recette. Mets à jour SUIVI.md (feature recherche : implémentation terminée, recette en cours) et prompts.md. Commandes git en lecture seule seulement.
```

## Revue par le relecteur (conversation neuve, après /clear)

```text
Tu es le relecteur de GearShare. Suis exactement les consignes de .github/agents/relecteur.agent.md pour la branche feature/recherche (dossier docs/features/recherche/). Tu ne modifies, ne crées et ne supprimes aucun fichier. La seule commande autorisée en plus de la lecture et de git diff main...HEAD est docker compose run --rm backend pytest -q. Rends chaque défaut au format demandé, puis ce que tu as vérifié pour chaque ligne de la checklist sans défaut.
```

## Correctifs de revue

Défauts trouvés par le relecteur (Claude Code, conversation neuve). Défaut 2 vérifié à moitié faux par moi avec l'aide de Claude (chat), défaut 3 refusé faute de tests frontend dans le dépôt.

```text
Correctifs de la revue de feature/recherche. Lis AGENTS.md, le plan et la fin du journal pour le contexte.
Interdit : git push, git commit, git reset, git checkout, git stash, rm -rf, docker compose down. Git en lecture seule autorisé.

Écris d'abord les tests, vérifie qu'ils échouent, puis corrige :
1. q contenant un caractère NUL (\x00) : 422 sur q avec un message en français, au lieu de la 500 actuelle.
2. tarif_max : d'abord deux tests qui doivent déjà passer (tarif_max=1000000 donne 200, tarif_max=4.995 n'inclut pas un objet à 5 €), puis un test tarif_max=1e200000 qui doit donner 200 et pas 500. Corrige en ramenant dans le validateur tout tarif supérieur à 999999.99 (maximum de la colonne Numeric(8, 2), dans une constante nommée) à cette valeur, sans nouveau message.
3. Frontend : la page n'est acceptée que si elle ne contient que des chiffres ASCII (isascii et isdigit), pour refuser 2_0, +2 et les chiffres pleine chasse. Vérifie avec curl page=2_0 et page=2.
4. Plan, section 5 : note que le downgrade supprime unaccent et pg_trgm même s'ils existaient avant la migration, sans modifier la migration. Note aussi, dans les fichiers de l'étape 1, l'ajout de backend/alembic/env.py décidé pendant l'étape.

Lance le lint et toute la suite, montre-moi les sorties. Ajoute une entrée « Correctifs de revue » dans journal.md : défauts trouvés par le relecteur (Claude Code, conversation neuve), défaut 2 vérifié à moitié faux par Rémy avec l'aide de Claude (chat), défaut 3 refusé par Rémy faute de tests frontend dans le dépôt, la recette couvrant AC-03.4 et AC-03.6. Mets à jour prompts.md avec le prompt du relecteur et celui-ci.
```

Défaut trouvé par moi à la relecture du correctif de revue, avec l'aide de Claude (chat).

```text
Défaut trouvé par Rémy à la relecture du correctif de revue, avec l'aide de Claude (chat) : tarif_max=1e-200000 donne encore une 500 (vérifié par curl), car un nombre minuscule fait déborder le numeric de PostgreSQL.
Écris d'abord le test, vérifie qu'il échoue, puis corrige : dans le validateur de tarif_max, après le plafond TARIF_JOUR_MAX, arrondis au centime inférieur (quantize à 0.01, ROUND_FLOOR). C'est équivalent pour la comparaison, puisque tarif_jour est au centime près. Tests : tarif_max=1e-200000 donne 200 et une liste vide, tarif_max=4.999 inclut un objet à 4.99, et le test 4.995 existant passe toujours. Vérifie aussi par curl 1e-200000 et 0.001. Lint et suite complète. Ajoute une ligne à l'entrée « correctifs de revue » du journal, et le prompt dans prompts.md. Git en lecture seule.
```

## Correctifs de la revue Copilot

Défauts trouvés par la revue Copilot de la PR #11 (niveau Lite), le second introduit par le correctif de revue sur le numéro de page.

```text
Correctifs de la revue Copilot de la PR #11 (branche feature/recherche). Lis AGENTS.md et la fin du journal pour le contexte.
Interdit : git push, git commit, git reset, git checkout, git stash, rm -rf, docker compose down. Git en lecture seule autorisé.

1. backend/alembic/env.py : include_object n'exclut items_recherche_trgm_idx que si l'index existe des deux côtés (compare_to n'est pas None). Un index manquant ou en trop doit de nouveau être détecté. Vérifie-le sur gearshare_mesure : supprime l'index, lance alembic check sur cette base (il doit signaler l'index manquant), recrée l'index avec le SQL exact de la migration 363a6499aed3, relance alembic check (aucune différence). Relance aussi alembic check sur gearshare.
2. Frontend : une page de plusieurs milliers de chiffres donne une 500, car int() refuse au-delà de 4 300 chiffres. Ce défaut vient de notre correctif de revue (try/except retiré). Au-delà de 100 chiffres (constante nommée), affiche le message « Le numéro de page est trop grand. » en 422, sans appeler l'API. Vérifie par curl une page de 5 000 chiffres, une de 20 chiffres (toujours la page au-delà de la dernière) et page=2.

Lint et suite complète. Entrée « Correctifs de la revue Copilot » dans journal.md : défauts trouvés par Copilot (niveau Lite), le second introduit par le correctif de revue, corrections décidées par moi. Ajoute une ligne au review.md, section 1, pour la revue Copilot. Mets à jour prompts.md.
```
