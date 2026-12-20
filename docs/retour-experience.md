# Retour d'expérience

Rédigé avec l'aide de Claude (chat) à partir de mon journal (`docs/suivi/journal.md`), relu et
corrigé par moi. Chaque fait cité est tracé dans le journal ou dans les fichiers `review.md` des
features.

## Mon organisation

- **Agents de code** : Claude Code aux séances 1 et 2, puis GitHub Copilot à partir de la séance 3
  et pour les features 01 à 03 (mode Agent pour coder, mode Plan pour le planificateur et le
  relecteur). Claude Code pour la feature 04, recherche et filtres (section dédiée plus bas).
- **Second LLM** : Claude (chat), pour préparer les prompts, m'aider à relire les diffs et mettre
  en forme certains documents. C'est lui qui a repéré une partie des défauts cités plus bas. Je
  lançais les commandes, je vérifiais chaque point et je décidais.
- **Moi** : les décisions de conception, les réponses aux questions de cadrage, la validation des
  fiches et des plans, les mutations, les recettes dans le navigateur, les commits et les PR.

## Ce qui a bien marché avec l'agent

- Le code des couches (repository, service, router) arrive vite et propre, dans les conventions
  d'`AGENTS.md`. Sur les étapes 4 à 6 de la demande de prêt et 2 à 3 du tableau de bord, je n'ai
  rien eu à corriger.
- Le skill `fiche-feature` pose de bonnes questions. Pour la demande de prêt, l'agent a relevé seul
  le risque de deux acceptations simultanées du même créneau. Pour le tableau de bord, il a vu seul
  qu'aucune migration n'était nécessaire.
- Ses tests sont bien pensés quand le prompt donne le piège : 1 acceptée sur 8 pour l'arrondi des
  moitiés, des durées toutes différentes pour les statuts exclus, `limit=1` pour prouver que le
  filtre passe avant la pagination.
- Le découpage en étapes, avec un commit par étape, rend chaque diff facile à relire.

Le plus gros gain n'est pas venu de l'agent lui-même, mais de la précision du prompt. Quand je
donnais les cas limites à l'avance (l'autre partie de la demande reçoit aussi 403, l'arrondi, le
401 laissé au gestionnaire global), il n'y avait plus rien à corriger après. À l'étape 3 de la
demande de prêt, sans ces consignes, il avait oublié deux cas de test.

## Où l'agent s'est trompé, et comment je l'ai vu

### Dans le code

| Erreur de l'agent | Comment je l'ai vue | Correction |
|---|---|---|
| `TEST_DATABASE_URL` remplacée par `******` dans `.env.example` (séance 4) | Relecture du dépôt | Valeur remise. Depuis, je relis les fichiers de configuration qu'il touche |
| Il signait « Claude Code » dans le journal (séance 4) | Relecture du journal | Consigne dans `.github/copilot-instructions.md`, puis dans `AGENTS.md` : il écrit son propre nom |
| Trigger de la séance 3 : `NOT EXISTS` inversait la règle « avis seulement sur une réservation terminée » | Mes tests SQL de contraintes : un cas passait alors qu'il devait échouer | Corrigé en `EXISTS`, base reconstruite |
| Migration de la contrainte `EXCLUDE` vide | `alembic revision --autogenerate` ne voit pas les `EXCLUDE` | Migration écrite à la main |
| Double `getattr` sur `exc.orig.diag`, refait sur la feature avis alors que je l'avais déjà simplifié | Relecture du diff | Simplifié, et règle ajoutée dans `AGENTS.md`. Il ne l'a plus refait |
| `created_at` sans valeur par défaut, toujours `NULL` (feature avis) | Relecture de la migration | Migration locale annulée, corrigée, réappliquée |
| `routers/items.py` modifié hors plan sans demander, `setattr` sur un objet SQLAlchemy, dépendance optionnelle avec un repli caché, `selectinload` inutile (feature avis) | Relecture du diff | 4 remarques renvoyées à l'agent |
| Lint jamais lancé malgré la commande dans `AGENTS.md` : 3 imports mal triés (feature avis) | Mon contrôle final | `ruff --fix`. Une consigne écrite n'est pas une garantie, la CI l'aurait bloqué |
| « Objet indisponible » (409) vérifié avant « propre objet » (403) (demande de prêt) | Relecture du service avec l'ordre 404, 403, 409 du projet | Remis dans l'ordre |
| 401 attrapé à 5 endroits du frontend au lieu du gestionnaire global (demande de prêt) | Relecture du diff : une session expirée aurait affiché un message au lieu de renvoyer vers la connexion | Corrigé à la main. La consigne fautive venait du plan et de mon propre prompt |

### Dans les plans

C'est là que l'agent s'est le plus trompé. Sur les trois features faites avec Copilot, chaque plan avait des trous :

- Des fichiers oubliés dans une étape : `tests/test_avis.py`, `conftest.py`,
  `schemas/reservation.py`, `api/deps.py`. Comme je dis à l'agent de ne toucher qu'aux fichiers
  listés, il les laisse de côté ou sort du périmètre.
- Le passage de la création « en attente » cassait tous les tests qui supposaient une réservation
  active, et le plan ne le voyait pas.
- Accepter une demande est une mise à jour du statut : sans traduction de l'erreur de contrainte,
  deux acceptations simultanées donnaient une 500.
- `GET /reservations/{id}` n'était pas dans le plan, alors que tout utilisateur connecté pouvait y
  lire la demande d'un autre.
- De faux tests backend pour des boutons du frontend.
- Une étape trop grosse pour être relue et mutée (tableau de bord).
- Le planificateur a mis lui-même un plan au statut validé, et a supprimé une ligne de décision qui
  m'était réservée.

Je les ai vus en relisant chaque plan avec la checklist du prof, avant toute ligne de code. J'ai
renvoyé mes remarques et vérifié les corrections. Pour la troisième feature, j'ai mis les erreurs
des plans précédents directement dans le prompt du planificateur, et il ne les a pas refaites.

### Dans les tests

- Sur la demande de prêt, j'ai fait lister les tests cassés avant toute correction, pour que
  l'agent ne puisse pas affaiblir un test pour le faire passer. Cette liste a montré que l'ancienne
  fixture faisait réserver à Alice son propre objet : la matrice d'annulation « propriétaire 200 »
  ne prouvait donc rien.
- Mon contrôle « au moins un test par critère » se faisait sur le nom des tests. Les features avis
  et demande de prêt avaient toutes les deux des `test_ac_01_1`, et le script comptait des tests
  d'avis pour la demande de prêt. J'ai ajouté le nom de la feature dans la convention
  (`test_stats_ac_...`).
- Les tests ne prouvent rien sur une migration, car `conftest.py` construit la base depuis le
  modèle. Pour chaque migration, je l'ai appliquée, j'ai testé le downgrade avec une vraie donnée,
  puis lancé `alembic check`.

### Le relecteur

L'agent relecteur a été le moins utile. Sur la feature avis, il a remonté deux faux positifs sur le
401. Sur la demande de prêt et le tableau de bord, il n'a fait que des remarques de périmètre, et il
n'a vu aucun des défauts trouvés pendant la relecture étape par étape. Une revue finale sur un gros
diff voit moins qu'une revue à chaque étape.

La revue Copilot sur GitHub a été plus utile. Sur le correctif de la suppression d'un objet
(PR #8), elle a vu une vraie course que j'avais laissée passer : entre la vérification des
réservations et le `DELETE`, une autre requête pouvait créer une réservation, et la cascade l'aurait
effacée. Même leçon que la contrainte `EXCLUDE` : la base doit avoir le dernier mot. En corrigeant,
l'agent a aussi trouvé de lui-même que la cascade de SQLAlchemy sur `Item.reservations` aurait
contourné la contrainte en base.

### Les mutations

À chaque étape, j'ai cassé une règle à la main pour vérifier qu'un test passe au rouge. Elles ont
toutes été détectées, mais elles m'ont surtout montré quel test protège quoi. Sans la traduction de
l'erreur dans `activate()`, seul le test de course échoue : c'est le seul test qui protège le
savepoint. Sur la feature avis, aucun test ne protégeait la traduction de `IntegrityError` : une
mutation serait restée verte, et j'ai ajouté le test qui manquait.

## Retour sur la review de la séance 1

Ma review de la séance 1 (`docs/tp/seance-1/REVIEW.md`) avait 8 lignes « OK » sur 8. Elle vérifiait
que le code respectait les consignes du TP, pas ce qui pouvait mal tourner. Deux limites que j'avais
seulement notées en bas sont devenues du vrai travail plus tard : le chevauchement des réservations
(la contrainte `EXCLUDE` de la feature 01) et l'absence du 404 et du 409 dans `/docs` (PR #2). Je
n'ai pas réécrit ce fichier. Aujourd'hui, je commencerais une review par les cas qui cassent, comme
les mutations me l'ont appris.

## Difficultés techniques

- **Les courses** : un contrôle en Python ne suffit pas contre deux requêtes simultanées. Il faut
  une contrainte `EXCLUDE` (avec `btree_gist`), puis traduire son erreur en 409 dans un savepoint.
  Piège : si l'objet est modifié avant d'ouvrir le savepoint, l'erreur part hors du `try`.
- **Alembic** ne détecte ni les `EXCLUDE` ni les changements de `CHECK`. Ces migrations sont écrites
  ou complétées à la main, et un downgrade peut perdre de l'information (une demande refusée
  redevient annulée).
- **La confidentialité** : filtrer en SQL avant la pagination, répondre 404 plutôt que 403 en
  lecture pour ne pas révéler qu'une demande existe, ne jamais accepter d'identifiant de
  propriétaire dans la requête.
- **Les montants** : `Decimal` de bout en bout, renvoyé en chaîne dans le JSON, et `ROUND_HALF_UP`,
  car `round()` en Python arrondit 12,5 à 12.
- **Les outils** : ma version de VS Code n'affiche pas les agents personnalisés, je les ai utilisés
  en mode Plan avec leur fichier comme consignes. Le quota de revue de Copilot m'a fait passer en
  niveau Lite.

## Feature 04 avec Claude Code

J'ai fait la recherche et les filtres avec Claude Code, avec le même flow : fiche, plan, une étape
à la fois, relecteur en conversation neuve, PR avec revue Copilot.

- **Différence avec Copilot** : Claude Code pose ses questions de cadrage par séries avant
  d'écrire, et il s'arrête bien aux points d'arrêt du plan. Il a aussi signalé ses propres écarts,
  comme une commande git lancée alors que je l'avais interdite.
- **Où il s'est trompé** : à l'étape 1, Alembic voyait une fausse différence sur l'index
  d'expression, et son essai d'alignement n'a rien donné. J'ai choisi d'exclure cet index de la
  comparaison, mais trop largement : un index supprimé n'était plus détecté. C'est la revue
  Copilot qui l'a vu.
- **Un correctif qui crée un défaut** : pour refuser `page=2_0`, le relecteur a proposé de
  remplacer un `try/except` par `isdigit()`, et je l'ai fait appliquer. Une page de plusieurs
  milliers de chiffres donnait alors une 500. Repéré aussi par la revue Copilot.
- **Le relecteur** : cette fois, il a trouvé de vrais défauts (caractère nul, tarif géant,
  `page=2_0`), alors qu'il n'avait fait que des remarques de périmètre sur les features
  précédentes.
- **Les entrées extrêmes** : cinq 500 corrigées en tout (`skip` énorme, caractère nul, tarif
  géant, tarif minuscule, page trop longue). Aucune n'était dans les critères de la fiche. Pour une
  route publique, il faut prévoir les entrées absurdes dès la fiche.
- **Les mesures** : je les ai lancées moi-même. Le terme fréquent ne gagne rien avec l'index, ce
  que je n'aurais pas su expliquer sans lire les plans (`docs/features/recherche/MESURES.md`).

## Pistes d'amélioration

- Donner tout de suite les pièges connus dans le prompt (ordre des codes d'erreur, cas de l'autre
  partie, 401 global). C'est ce qui a le plus réduit les corrections.
- Faire vérifier par l'agent, à chaque étape, que les fichiers touchés sont bien dans le plan, et lui
  faire lancer le lint et les tests avant de rendre la main.
- Ajouter des tests automatisés du frontend : boutons, libellés et redirections ne sont vérifiés que
  par ma recette manuelle.
- Garder un historique des statuts des réservations : une réservation acceptée puis annulée ne se
  distingue plus d'un retrait, ce qui fausse le taux d'acceptation du tableau de bord.
- Mettre les changements d'outillage (README, `AGENTS.md`, skill) dans leur propre PR. Le relecteur
  l'a signalé deux fois.
