# Fiche feature — Tableau de bord du prêteur

**Statut** : validée
**Auteurs** : Rémy ; rédigé avec GitHub Copilot (mode Agent) à partir des réponses de cadrage
**Date** : 2026-12-03

## 1. Le problème

Un prêteur qui publie plusieurs objets ne sait pas facilement lesquels sont les plus demandés,
combien de jours ils ont été prêtés ni quel revenu ils représentent selon leur tarif. Aujourd'hui,
il doit ouvrir chaque objet et compter les demandes manuellement. Aucun signal quantitatif
complémentaire n'a été fourni au cadrage.

## 2. L'hypothèse et la métrique

> Si le prêteur dispose d'une vue synthétique et triée de l'activité de chacun de ses objets, il
> pourra repérer rapidement les objets les plus demandés et suivre leur utilisation et leur revenu
> estimé sans examiner chaque objet séparément.

- **Métrique** : lors d'un test d'usage, part des prêteurs capables d'identifier l'objet le plus
  demandé et d'expliquer son taux d'acceptation sans ouvrir les fiches objet ; temps nécessaire
  pour réaliser ces tâches.

## 3. Les utilisateurs concernés

- **Prêteur connecté** : consulter les demandes, décisions, jours prêtés et revenus estimés de
  chacun de ses objets ainsi que le total de son activité.
- **Utilisateur non connecté** : ne peut pas consulter le tableau et est renvoyé vers la connexion.

## 4. User stories et critères d'acceptation

Format des stories : *En tant que [rôle], je veux [action] afin de [bénéfice].*
Format des critères : *Given / When / Then*, observables de l'extérieur. **Incluez les cas de
refus** (non connecté, pas le droit, ressource absente, doublon, donnée invalide).

### US-01 — Consulter les statistiques de ses objets

En tant que prêteur connecté, je veux consulter l'activité de tous mes objets et un total afin de
repérer les objets demandés et comprendre leur utilisation et leur revenu estimé.

```text
AC-01.1  Given je suis connecté et j'ai publié plusieurs objets, dont certains sans réservation
         When je consulte le tableau
         Then je vois une ligne pour chacun de mes objets, y compris ceux sans demande, avec le
              nombre de réservations tous statuts confondus depuis toujours, et les lignes sont
              triées par nombre de demandes décroissant, puis par titre dans l'ordre alphabétique
              et par identifiant

AC-01.2  Given un de mes objets a des réservations en attente, actives, terminées, refusées ou
              annulées
         When je consulte sa ligne
         Then les demandes reçues comptent tous ces statuts et leur répartition distingue les
              demandes en attente, acceptées (actives ou terminées), refusées et annulées

AC-01.3  Given un de mes objets a au moins une demande acceptée ou refusée
         When je consulte son taux d'acceptation
         Then il est calculé par demandes acceptées divisées par demandes acceptées et refusées,
              sans compter les demandes en attente ni les demandes annulées, et il est affiché en
              pourcentage entier arrondi au plus proche, les moitiés vers le haut

AC-01.4  Given un de mes objets n'a encore reçu aucune décision
         When je consulte son taux d'acceptation
         Then le tableau affiche « pas encore de décision » au lieu de 0 %

AC-01.5  Given un de mes objets a des réservations actives ou terminées, y compris des réservations
              actives dont le créneau est à venir
         When je consulte ses jours prêtés ou réservés et son revenu estimé
         Then les jours prêtés ou réservés sont calculés sur les dates prévues des créneaux, par
              somme des durées date de fin moins date de début, date de fin exclue, pour ces
              réservations uniquement ; le libellé affiché est « jours prêtés ou réservés » et
              le revenu estimé est cette durée multipliée par le tarif journalier actuel de l'objet,
              affiché en euros avec deux décimales

AC-01.6  Given j'ai publié plusieurs objets
         When je consulte le total
         Then il additionne les nombres de réservations, les répartitions par statut, les jours
              prêtés et les revenus estimés de mes objets, et son taux est recalculé à partir du
              total des demandes acceptées et refusées, avec le même affichage et le même arrondi
              que les taux par objet

AC-01.7  Given je suis connecté mais je n'ai publié aucun objet
         When je consulte le tableau
         Then je vois le message « Vous n'avez encore publié aucun objet », des compteurs, jours
              prêtés et revenus à zéro, ainsi que « pas encore de décision » pour le taux global

AC-01.8  Given je ne suis pas connecté
         When je tente de consulter le tableau
         Then l'accès est refusé et je suis renvoyé vers la connexion

AC-01.9  Given je suis connecté et d'autres utilisateurs possèdent des objets sur lesquels j'ai
              envoyé des demandes
         When je consulte le tableau
         Then aucun objet dont je ne suis pas propriétaire ni ses réservations n'apparaît, et je
              ne peux pas demander le tableau pour l'identifiant d'un autre prêteur
```

## 5. Hors périmètre

- Filtrer les statistiques par période ; le tableau couvre toute l'activité depuis toujours.
- Exporter les données en CSV ou PDF.
- Représenter les statistiques par des graphiques ; cette version affiche des nombres sous forme
  de tableau.
- Afficher des statistiques côté emprunteur sur les prêts effectués ou les dépenses.
- Comparer les prêteurs ou publier un classement.
- Fournir des statistiques globales de la plateforme à un administrateur.
- Conserver l'historique des tarifs ; le revenu est une estimation au tarif journalier actuel.
- Mettre en cache ou précalculer les statistiques ; elles sont recalculées à chaque consultation.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucune nouvelle table, colonne ou contrainte n'est nécessaire : les objets, leurs propriétaires, leurs tarifs et les réservations avec leurs statuts et dates existent déjà. Aucune migration n'est attendue. Les objets sans réservation doivent rester présents dans le résultat. |
| Modèle métier (règles, où elles sont vérifiées) | Les agrégats doivent être calculés à partir des réservations de chaque objet appartenant au prêteur connecté. Les règles de comptage, de taux, de durée prévue à date de fin exclue pour les réservations acceptées actives ou terminées, de revenu au tarif actuel affiché en euros avec deux décimales et d'arrondi doivent être cohérentes entre les lignes et le total. |
| API (routes, codes de statut) | Ajouter une lecture de synthèse accessible au prêteur connecté et un schéma de réponse décrivant les lignes et le total. L'identité du prêteur vient de l'utilisateur authentifié ; aucun identifiant de prêteur n'est fourni par la requête. |
| Autorisation (qui a le droit de quoi) | Le tableau est réservé aux utilisateurs connectés. Le filtrage des objets par propriétaire et l'agrégation de leurs réservations doivent être faits côté serveur. Les réservations d'objets empruntés par l'utilisateur ne constituent pas des statistiques de ses propres objets. |
| Frontend (écrans, formulaires) | Ajouter une page de tableau de bord accessible depuis la navigation, affichant les lignes triées, les indicateurs, le total et l'état vide. La page utilise l'API backend avec le jeton de session ; l'accès non authentifié conduit à la connexion. |
| Prérequis absents de l'existant | Les modèles Item et Reservation, leurs relations, les statuts utilisés par les calculs, les tarifs journaliers et l'identité authentifiée existent. En revanche, il n'existe pas de lecture agrégée par propriétaire, de schéma de statistiques, ni de page de tableau de bord ou d'entrée de navigation correspondante. |

### 6.2. Risques

- **Sécurité** : une erreur de filtrage pourrait divulguer les objets ou l'activité d'un autre
  prêteur ; l'API doit dériver l'identité de la session et appliquer le filtre avant de renvoyer les
  agrégats.
- **Données** : les revenus historiques ne peuvent pas être reconstruits après une modification
  du tarif ; ils sont volontairement estimés au tarif actuel et ne représentent pas des paiements.
  Une réservation acceptée puis annulée passe au statut `annulee` ; sans historique des statuts,
  il n'est plus possible de savoir qu'elle avait été acceptée. Elle est donc exclue du taux
  d'acceptation et des jours prêtés ou réservés. Cette limite est assumée.
- **Performance** : les agrégats couvrent toute l'activité et sont recalculés à chaque visite.
  La requête devra éviter de charger sans limite des réservations dans le frontend et préserver les
  objets sans réservation.
- **Interprétation** : la période est sans limite, les réservations annulées restent comptées dans
  les demandes reçues, mais pas dans les décisions ni les jours prêtés ou réservés ; ces
  conventions doivent être rendues explicites dans l'interface.

### 6.3. Taille estimée

**M** — Les données et statuts requis existent déjà, sans migration. Il faut toutefois ajouter une
lecture agrégée sécurisée côté backend ainsi qu'une page, une réponse dédiée et une navigation côté
frontend, puis vérifier les calculs des statuts, du total et de l'arrondi.

## 7. Options et compromis

Une ligne par choix structurant. La colonne « Décision » est remplie par vous, pas par l'agent.

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Où calculer les agrégats ? | Agréger les réservations par objet dans la requête de lecture en base | Charger les objets et réservations puis agréger les données côté service | A. Une seule requête : LEFT JOIN des réservations sur les objets du prêteur, comptages conditionnels et sommes, GROUP BY objet. La base fait le calcul sans charger toutes les réservations en Python. Le LEFT JOIN garde les objets sans réservation (piège vu à la séance 3, requête R4). |
| Comment départager des objets ayant le même nombre de demandes ? | Ordre stable : titre, puis identifiant | Autre règle, par exemple la date de publication | A. L'ordre est toujours le même, donc les tests sont reproductibles. Reporté dans AC-01.1. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, avec une ligne pour chacun des objets du prêteur, les répartitions par statut,
  les taux d'acceptation, les jours prêtés ou réservés, les revenus estimés au tarif actuel, le
  total, le tri décroissant avec départage par titre alphabétique puis identifiant, l'état vide et
  la protection des statistiques privées.
- **V2** : filtres par période ou export, si le besoin est confirmé.
- **Plus tard / backlog** : graphiques, statistiques emprunteur, comparaisons entre prêteurs et
  statistiques globales pour l'administration.

## 9. Questions ouvertes

Aucune à ce stade.
