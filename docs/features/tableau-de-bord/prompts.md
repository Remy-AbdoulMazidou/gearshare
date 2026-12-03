# Prompts, feature tableau de bord du prêteur

Prompts donnés à GitHub Copilot, copiés tels quels. Réponses aux questions préparées avec l'aide
de Claude (chat), choix faits par moi.

## Fiche feature, avec le skill fiche-feature

Nouvelle conversation, mode Interactive.

```text
/fiche-feature Nouvelle feature « tableau de bord du prêteur », à ranger dans docs/features/tableau-de-bord/. Le préfixe des noms de tests sera stats. Voici l'intuition de départ :

« Un prêteur qui publie plusieurs objets ne sait pas lesquels sont vraiment demandés, combien de jours ils ont été prêtés ni ce qu'ils lui auraient rapporté. Pour le savoir, il doit ouvrir chaque objet un par un et compter les demandes à la main. »
```

Le skill a posé trois séries de questions : les indicateurs et leurs règles de calcul, l'accès et
le hors périmètre, puis le calcul du taux global et l'affichage. Mes choix :

- Indicateurs par objet : demandes reçues tous statuts, répartition par statut, taux d'acceptation, jours prêtés, revenus estimés au tarif actuel. Une ligne de total. Objets sans demande affichés avec des zéros. Tri par nombre de demandes décroissant. Pas de filtre de période.
- Taux d'acceptation : acceptées divisé par (acceptées + refusées), sans les demandes en attente ni les retraits, « pas encore de décision » au lieu d'une division par zéro.
- Taux global : ratio des décisions cumulées et non moyenne des taux par objet, sinon un objet à une seule décision pèse autant qu'un objet à dix.
- Pourcentage entier, moitiés vers le haut, comme l'arrondi de la réputation (le round de Python arrondit 66,5 à 66).
- Accès : utilisateur connecté, seulement ses objets, identité tirée de la session, aucun identifiant de prêteur dans la requête.

Itération après ma relecture (4 remarques) :

```text
Relecture de la fiche par Rémy. Corrige docs/features/tableau-de-bord/fiche.md avec ces remarques, sans modifier aucun autre fichier, et laisse le statut à brouillon et la colonne Décision vide :

1. Section 6.2, risque Données : une réservation acceptée puis annulée passe au statut annulee. Sans historique des statuts, on ne peut plus savoir qu'elle avait été acceptée : elle sort du taux d'acceptation et des jours prêtés. Limite assumée.
2. AC-01.5 : les jours sont calculés sur les dates prévues du créneau (la clôture n'enregistre pas de date réelle) et incluent les réservations actives à venir. Le libellé affiché est « jours prêtés ou réservés ».
3. AC-01.5 : le revenu estimé est affiché en euros avec deux décimales.
4. AC-01.1 : à nombre de demandes égal, les objets sont triés par titre dans l'ordre alphabétique, puis par identifiant. Retire la question ouverte correspondante de la section 9.
```

Copilot a supprimé la ligne du départage de la section 7 au lieu de la laisser à ma décision. Remise
à la main avec la décision et sa raison.

## Plan d'implémentation

Mode Plan de Copilot avec le fichier du planificateur comme consignes. Le prompt reprend les erreurs
des plans des features avis et demande de prêt.

```text
Joue le rôle de l'agent défini dans .github/agents/planificateur.agent.md et suis ses instructions à la lettre : tu ne modifies aucun fichier.

La fiche validée est docs/features/tableau-de-bord/fiche.md. Le modèle à remplir est docs/templates/plan-implementation.md. Respecte AGENTS.md, en particulier le nouveau nommage des tests test_stats_ac_01_<critère>_... et les commandes lancées depuis le conteneur backend (tests/... et non backend/tests/...). Inspire-toi de docs/features/demande-pret/plan.md pour la forme.

Erreurs des plans précédents à ne pas refaire :
- Liste tous les fichiers touchés par chaque étape, y compris les fichiers de tests, conftest.py et la navigation du frontend (base.html).
- Les critères observables seulement dans le navigateur (redirection vers la connexion, libellés, message de l'état vide) sont rattachés à une recette manuelle, pas à de faux tests backend. Côté API, le refus d'un visiteur se teste par un 401.
- Dans le frontend, le 401 reste au gestionnaire global de frontend/app/main.py.
- Prévois un test qui prouve qu'un objet sans réservation apparaît avec des zéros, un test du départage du tri, un test de l'arrondi des moitiés vers le haut, et un test qui compte les requêtes SQL (une seule requête d'agrégation).

Rends le plan complet dans ta réponse, en Markdown, prêt à être enregistré dans docs/features/tableau-de-bord/plan.md.
```

Itération après ma relecture (5 remarques), en mode Interactive :

```text
Relecture du plan par Rémy. Écris le plan dans docs/features/tableau-de-bord/plan.md avec ces corrections, sans modifier aucun autre fichier et sans rien implémenter. Laisse le statut à brouillon : c'est moi qui valide.

1. Découpe en 4 étapes, un commit chacune :
   - Étape 1 : repository et service (agrégation SQL et calculs). Tests au niveau du service : objet sans réservation à zéro, répartition des statuts, taux et arrondi des moitiés, taux absent sans décision, jours et revenu, total, tri et départage, une seule requête SQL.
   - Étape 2 : schéma, route GET /stats, inclusion dans main.py, cas OpenAPI. Tests de l'API : 401 du visiteur, objets d'un autre prêteur absents, aucun objet.
   - Étape 3 : frontend.
   - Étape 4 : recette finale (contrôle critère par test, lint, recette manuelle).
2. Le revenu est un Decimal de bout en bout, jamais un float (même raison que NUMERIC et pas FLOAT en base). Écris dans le plan que Pydantic le renvoie en chaîne dans le JSON (par exemple "42.50"), que les tests comparent cette chaîne et que le frontend l'affiche telle quelle suivie de « € ».
3. AC-01.9 : ajoute test_stats_ac_01_9_parametre_owner_id_ignore. Alice appelle GET /stats?owner_id=<id de Bob> et reçoit ses propres statistiques.
4. Étape 3 : ajoute sous le tableau une courte légende qui rappelle les conventions (taux sans les demandes en attente ni les annulées, jours sur les dates prévues avec la date de fin exclue, revenu au tarif actuel), exigée par le risque Interprétation de la fiche. Vérifiée dans la recette manuelle.
5. Retire docs/ des fichiers touchés (prompts.md, SUIVI.md, journal.md) et la consigne sur le journal : les traces sont écrites par moi, et prompts.md existe déjà.
```

## Étape 1 du plan : repository, service et calculs

Nouvelle session, mode Interactive.

```text
Implémente uniquement l'étape 1 de docs/features/tableau-de-bord/plan.md (repository, service et calculs).
Lis d'abord AGENTS.md, docs/features/tableau-de-bord/fiche.md et l'étape 1 du plan.
Ne touche qu'aux fichiers listés dans l'étape 1. Pas de route ni de schéma à cette étape.

Points précis :
- Une seule requête SQL : LEFT OUTER JOIN des réservations sur les objets du propriétaire, comptages conditionnels par statut, somme des durées (date_fin - date_debut) des seules réservations active et terminee, COALESCE à 0, GROUP BY objet, tri en base (demandes décroissantes, titre, identifiant).
- Montants en Decimal, jamais en float. Un revenu à zéro vaut Decimal("0.00") et pas Decimal("0") : quantize à deux décimales, ligne par ligne et pour le total.
- Taux : Decimal, ROUND_HALF_UP vers l'entier, None si aucune décision. Le taux total est recalculé à partir des compteurs totaux.
- Le test qui compte les requêtes suit la méthode de test_ac_05_1_proprietaire_voit_toutes_les_demandes_de_son_objet dans tests/test_reservations.py (event before_cursor_execute sur la connexion de la session).
- Chaque test crée les réservations dont il a besoin directement en base, avec des statuts explicites.

À la fin, lance la suite complète et la commande de lint d'AGENTS.md. Ne modifie pas les fichiers de docs/. Ne lance ni git commit ni git push.
```

## Étape 2 du plan : schéma, route et OpenAPI

Même session que l'étape 1.

```text
Implémente uniquement l'étape 2 de docs/features/tableau-de-bord/plan.md (schéma, route GET /stats, cas OpenAPI).
Ne touche qu'aux fichiers listés dans l'étape 2.

Points précis :
- Le router suit le modèle des autres (dépendance de service avec Annotated et Depends, CurrentUser, responses={**ERREUR_401}). L'identité vient uniquement de current_user.id.
- Les schémas de réponse sont des modèles Pydantic construits à partir des dataclasses du service. Le revenu est un Decimal : vérifie dans un test que le JSON contient bien la chaîne "105.00" et "0.00" pour un objet sans réservation.
- test_stats_ac_01_9_objets_d_un_autre_preteur_absents : Alice a envoyé une demande sur un objet de Bob, cet objet n'apparaît pas dans les statistiques d'Alice, et les réservations de Bob n'entrent dans aucun compteur.
- test_stats_ac_01_9_parametre_owner_id_ignore : Bob a des objets, Alice appelle GET /stats?owner_id=<id de Bob> et reçoit uniquement ses objets à elle.
- Ajoute le cas ("get", "/stats", [401]) dans tests/test_openapi.py.

À la fin, lance la suite complète et la commande de lint d'AGENTS.md. Ne modifie pas les fichiers de docs/. Ne lance ni git commit ni git push.
```

## Étape 3 du plan : frontend

Nouvelle session, mode Interactive. Prompt écrit après lecture de base.html et du gestionnaire global de frontend/app/main.py.

```text
Implémente uniquement l'étape 3 de docs/features/tableau-de-bord/plan.md (frontend).
Lis d'abord AGENTS.md, la fiche et l'étape 3 du plan. Ne touche qu'aux fichiers listés dans l'étape 3.

Points précis :
- Route GET /tableau-de-bord avec le paramètre Token, sur le modèle de frontend/app/routers/items.py. Elle appelle api_client.get_stats(token) même sans jeton : l'API répond 401 et le gestionnaire global de main.py renvoie vers /connexion?suivant=/tableau-de-bord. Aucun try/except sur ApiError dans cette route.
- Dans base.html, le lien « Tableau de bord » va dans le bloc {% if request.cookies.get("access_token") %} déjà existant.
- Tableau : une ligne par objet dans l'ordre de l'API, le titre en lien vers /items/<id>, colonnes demandes, en attente, acceptées, refusées, annulées, taux, jours prêtés ou réservés, revenu estimé. Une ligne Total en bas.
- Taux : « 13 % », ou « pas encore de décision » quand la valeur est None.
- Revenu : la chaîne de l'API telle quelle suivie de « € », jamais convertie en float.
- Aucun objet : le message « Vous n'avez encore publié aucun objet », puis la ligne Total à zéro.
- Légende sous le tableau : le taux ne compte ni les demandes en attente ni les annulées, les jours sont calculés sur les dates prévues avec la date de fin exclue, le revenu utilise le tarif journalier actuel.
- Pas de |safe : les titres restent échappés.

À la fin, lance la commande de lint d'AGENTS.md et la suite backend. Ne modifie pas les fichiers de docs/. Ne lance ni git commit ni git push.
```
