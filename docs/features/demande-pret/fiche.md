# Fiche feature — Demande de prêt

**Statut** : validée
**Auteurs** : Rémy. Rédigé avec GitHub Copilot (mode Agent) à partir de mes réponses de cadrage,
relu et corrigé par moi. Décisions de la section 7 prises par moi avec l'aide de Claude.
**Date** : 2026-11-22

## 1. Le problème

Aujourd'hui, une réservation créée par un emprunteur est immédiatement active : le prêteur ne donne jamais son accord et découvre le prêt une fois qu'il est décidé. Le prêteur perd ainsi le contrôle de son matériel. Il ne peut pas refuser un emprunteur ou un créneau qui ne lui convient pas, même si plusieurs utilisateurs souhaitent emprunter le même objet.

Ce manque de contrôle pousse certains prêteurs à hésiter ou renoncer à publier du matériel de valeur.

## 2. L'hypothèse et la métrique

> Si les emprunteurs doivent obtenir l'accord du prêteur avant qu'une réservation devienne active, alors les prêteurs oseront davantage publier du matériel de valeur.

- **Métrique principale** : nombre d'annonces de matériel de valeur publiées ou mises à disposition, comparé avant et après la fonctionnalité.
- **Métriques de suivi** : proportion des demandes acceptées, refusées et retirées ; nombre de demandes envoyées par annonce ; nombre de réservations actives issues d'une demande acceptée.

## 3. Les utilisateurs concernés

- **Emprunteur** : demander un prêt sur un créneau précis, connaître l'état de sa demande et retirer une demande encore en attente.
- **Prêteur** : examiner les demandes pour son matériel, accepter ou refuser chaque demande et garder la maîtrise des créneaux réservés.
- **Visiteur** : consulter les créneaux déjà réservés ou actifs sans accéder aux demandes privées.

## 4. User stories et critères d'acceptation

### US-01 — Envoyer une demande de prêt

En tant qu'emprunteur connecté, je veux demander un prêt sur un objet et un créneau afin d'obtenir l'accord du propriétaire avant qu'une réservation ne devienne active.

```text
AC-01.1  Given je suis connecté, je consulte un objet disponible qui ne m'appartient pas
         When j'envoie une demande pour des dates validées et sans conflit avec une réservation active
         Then ma demande est créée en attente et je vois un message indiquant que ma demande est envoyée

AC-01.2  Given je ne suis pas connecté
         When je tente d'envoyer une demande de prêt
         Then la demande est refusée

AC-01.3  Given je suis connecté
         When je tente d'envoyer une demande pour un objet qui n'existe pas
         Then la demande est refusée

AC-01.4  Given je suis connecté
         When je tente d'envoyer une demande pour un objet marqué indisponible
         Then la demande est refusée

AC-01.5  Given je suis connecté
         When je tente d'envoyer une demande pour mon propre objet
         Then la demande est refusée

AC-01.6  Given je suis connecté
         When je sélectionne une date de fin antérieure ou égale à la date de début
         Then la demande est refusée

AC-01.7  Given je suis connecté
         When je demande un créneau qui chevauche une réservation déjà active
         Then la demande est refusée

AC-01.8  Given j'ai déjà une demande en attente sur un objet
         When j'envoie une autre demande pour le même objet sur un créneau qui chevauche
         Then la seconde demande est refusée

AC-01.9  Given plusieurs emprunteurs envoient des demandes en attente pour le même créneau
         When les demandes sont enregistrées
         Then toutes les demandes restent en attente jusqu'à une réponse du propriétaire
```

### US-02 — Accepter une demande

En tant que prêteur, je veux accepter une demande en attente afin de rendre le créneau réservé à l'emprunteur concerné.

```text
AC-02.1  Given je suis connecté et je suis le propriétaire de l'objet
         When j'accepte une demande encore en attente dont le créneau n'est pas occupé
         Then la demande devient une réservation active, affichée comme acceptée

AC-02.2  Given je ne suis pas connecté
         When je tente d'accepter une demande
         Then l'action est refusée

AC-02.3  Given je suis connecté
         When je tente d'accepter une demande qui n'existe pas
         Then l'action est refusée

AC-02.4  Given je suis connecté et je ne suis pas le propriétaire de l'objet
         When je tente d'accepter une demande
         Then l'action est refusée

AC-02.5  Given je suis connecté et je suis le propriétaire
         When j'accepte une demande déjà acceptée, refusée ou annulée
         Then l'action est refusée

AC-02.6  Given une demande est encore en attente
         When son créneau est devenu occupé par une réservation active
         Then l'acceptation est refusée
```

### US-03 — Refuser une demande

En tant que prêteur, je veux refuser une demande en attente afin de signaler à l'emprunteur que je ne retiens pas son créneau.

```text
AC-03.1  Given je suis connecté et je suis le propriétaire de l'objet
         When je refuse une demande encore en attente
         Then la demande passe au statut refusée

AC-03.2  Given je ne suis pas connecté
         When je tente de refuser une demande
         Then l'action est refusée

AC-03.3  Given je suis connecté
         When je tente de refuser une demande qui n'existe pas
         Then l'action est refusée

AC-03.4  Given je suis connecté et je ne suis pas le propriétaire de l'objet
         When je tente de refuser une demande
         Then l'action est refusée

AC-03.5  Given je suis connecté et je suis le propriétaire
         When je refuse une demande déjà acceptée, refusée ou annulée
         Then l'action est refusée
```

### US-04 — Retirer une demande

En tant qu'emprunteur, je veux retirer ma demande tant qu'elle est en attente afin que le prêteur ne traite pas une demande dont je n'ai plus besoin.

```text
AC-04.1  Given je suis connecté et je suis l'emprunteur de la demande
         When je retire une demande encore en attente
         Then la demande passe au statut annulée et reste consultable

AC-04.2  Given je ne suis pas connecté
         When je tente de retirer une demande
         Then l'action est refusée

AC-04.3  Given je suis connecté
         When je tente de retirer une demande qui n'existe pas
         Then l'action est refusée

AC-04.4  Given je suis connecté et je ne suis pas l'emprunteur de la demande
         When je tente de retirer cette demande
         Then l'action est refusée

AC-04.5  Given je suis connecté et je suis l'emprunteur
         When je tente de retirer une demande déjà acceptée, refusée ou annulée
         Then l'action est refusée
```

### US-05 — Suivre l'état d'une demande

En tant qu'emprunteur ou prêteur concerné, je veux voir l'état des demandes liées à un objet afin de connaître les décisions prises.

```text
AC-05.1  Given je suis connecté et je suis le propriétaire de l'objet
         When je consulte la page de cet objet
         Then je vois les demandes en attente, acceptées, refusées ou annulées liées à cet objet

AC-05.2  Given je suis connecté et je suis l'emprunteur d'une demande
         When je consulte la page de son objet
         Then je vois cette demande avec son statut et aucune demande d'un autre emprunteur

AC-05.3  Given je suis connecté et je ne suis ni propriétaire ni emprunteur concerné
         When je consulte la page d'un objet
         Then je ne vois aucune demande privée et je vois seulement les créneaux réservés

AC-05.4  Given je ne suis pas connecté
         When je consulte la page d'un objet
         Then je ne vois aucune demande, seulement les créneaux réservés

AC-05.5  Given une demande en attente concerne l'objet que je possède
         When je consulte cette demande
         Then je vois le nom de l'emprunteur qui la fait et je peux choisir Accepter ou Refuser

AC-05.6  Given une demande en attente concerne l'emprunteur connecté
         When je consulte cette demande
         Then je peux choisir Retirer ma demande

AC-05.7  Given une demande a reçu une réponse ou a été retirée
         When je consulte la page de l'objet
         Then les boutons Accepter, Refuser et Retirer ma demande ne sont plus proposés pour cette demande

AC-05.8  Given je viens d'envoyer une demande
         When la page de confirmation s'affiche
         Then le message indique que la demande est envoyée et en attente de réponse, sans annoncer une réservation confirmée
```

## 5. Hors périmètre

- Notifications par email ou dans l'application lorsqu'une demande arrive ou reçoit une réponse.
- Motif ou message joint à un refus.
- Messagerie entre emprunteur et prêteur.
- Modification d'une demande : il faut retirer la demande puis en créer une nouvelle.
- Expiration automatique d'une demande sans réponse.
- Refus automatique des autres demandes qui chevauchent lorsqu'une demande est acceptée : elles restent en attente.
- Acceptation automatique selon la réputation ou tout autre critère lié à l'emprunteur.
- Suppression d'une demande par son emprunteur ou par le propriétaire.
- Affichage des demandes aux visiteurs ou aux utilisateurs qui n'ont pas de droit de suivi.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Il faut représenter un état en attente distinct des réservations actives existantes, ainsi que les états acceptée, refusée et annulée. Une migration est nécessaire pour étendre les statuts autorisés ou pour ajouter une nouvelle entité de demande. Les demandes annulées doivent rester conservées. Les relations existantes vers l'objet et l'emprunteur doivent être réutilisées. |
| Modèle métier (règles, où elles sont vérifiées) | Les règles doivent vivre dans les services : identité du demandeur, propriété de l'objet, validité des dates, chevauchement avec les réservations actives, unicité logique des demandes en attente chevauchantes pour le même emprunteur et le même objet, acceptation sans créneau devenu occupé, refus des actions sur une demande déjà traitée. |
| API (routes, codes de statut) | Les opérations actuelles de création de réservation doivent devenir des opérations de demande tant que l'accord n'est pas donné. Il faut ajouter des opérations métier distinctes pour accepter, refuser et retirer, avec une représentation lisible des statuts. |
| Autorisation (qui a le droit de quoi) | Seul l'emprunteur qui a créé la demande peut la retirer. Seul le propriétaire de l'objet peut accepter ou refuser une demande. L'identité doit venir du jeton, jamais du corps de la requête. La lecture doit filtrer les demandes privées selon l'emprunteur et le propriétaire. |
| Frontend (écrans, formulaires) | La page objet doit afficher les statuts en attente, acceptée, refusée et annulée aux seuls utilisateurs autorisés. Elle doit proposer Accepter et Refuser au propriétaire pour une demande en attente, Retirer ma demande à son emprunteur, et remplacer le message de réservation confirmée par un message de demande en attente. |
| Prérequis absents de l'existant | L'existant ne possède ni état de demande en attente, ni action d'acceptation séparée, ni action de refus, ni action de retrait. Les réservations sont immédiatement actives et le modèle ne distingue pas encore une demande d'une réservation acceptée. Il faudra ajouter les statuts, les opérations de modèle métier, les filtres d'autorisation et les interfaces correspondantes. |

### 6.2. Risques

- **Sécurité** : filtrer strictement les demandes côté serveur pour éviter qu'un tiers consulte ou modifie une demande privée.
- **Concurrence** : deux demandes peuvent être acceptées pour le même créneau presque simultanément ; l'intégrité doit empêcher deux réservations actives chevauchantes même si les vérifications précèdent l'écriture.
- **Données existantes** : les réservations actives déjà présentes doivent rester actives et interprétées comme des réservations validées par le nouveau système, sans créer rétroactivement de demandes visibles ou privées.
- **Migration** : étendre les statuts sans modifier une migration déjà appliquée ; toute nouvelle contrainte doit être relue avec soin.
- **Performance** : les demandes doivent être filtrées par objet, emprunteur et statut côté requête afin d'éviter de charger puis masquer des données privées dans le frontend.
- **UX** : distinguer clairement demande en attente, réservation active, demande refusée, demande annulée et réservation terminée.

### 6.3. Taille estimée

**L** — Cette feature traverse la base de données, le modèle métier, l'API, les autorisations, les règles de concurrence et le frontend. Elle remplace le comportement immédiat de création de réservation par un nouveau cycle de demande, puis conserve les actions existantes d'annulation et de clôture.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Modèle des données | Réutiliser l'entité de réservation avec des statuts étendus | Ajouter une entité de demande séparée liée à une réservation créée à l'acceptation | A. Une demande est une réservation au statut en_attente. Une seule table, la contrainte EXCLUDE existante continue de protéger les réservations actives, et la clôture et les avis restent inchangés. |
| Statut d'une demande acceptée | Conserver uniquement le statut actif sur la réservation | Représenter séparément une demande acceptée puis la réservation active | A. Accepter fait passer en_attente à active. « Acceptée » est seulement le libellé affiché, pas un statut de plus. |
| Affichage privé des demandes | Filtrer côté API puis afficher la liste retournée | Charger toutes les données côté API et laisser le frontend masquer les demandes privées | A. Une donnée masquée par le frontend reste lisible dans la réponse de l'API. Le filtre doit être côté serveur. |
| Gestion des demandes concurrentes | Vérification métier accompagnée de la contrainte d'intégrité existante | Nouvelle contrainte ou verrouillage spécifique aux demandes en attente | A. La contrainte EXCLUDE ne porte que sur statut active : deux acceptations simultanées du même créneau sont départagées par la base, la seconde renvoie un conflit. Les demandes en attente peuvent se chevaucher. |
| Double couche objet/demande | Une demande contient directement objet, emprunteur, dates et état | Demande distincte puis réservation liée à la demande lorsqu'elle est acceptée | A. Même décision que la première ligne. |
| Expiration des demandes | Conserver toutes les demandes en attente sans traitement automatique | Ajouter plus tard une date d'expiration automatique | A. Pas d'expiration dans le MVP, elle est hors périmètre. |

## 8. MVP et itérations suivantes

- **MVP** : envoyer une demande en attente ; empêcher les demandes interdites ou chevauchantes ; accepter ou refuser une demande par le propriétaire ; retirer une demande par son emprunteur ; afficher les états avec les droits de visibilité définis ; ne pas supprimer les demandes retirées ou répondues ; préserver les réservations actives existantes.
- **V2** : notifications de nouvelle demande et de réponse ; raison ou message accompagnant un refus ; expiration configurable des demandes ; historique dédié des demandes par utilisateur.
- **Plus tard / backlog** : messagerie ; critères d'acceptation selon la réputation ; règles automatiques de refus ; recherche et filtres avancés sur les demandes.

## 9. Questions ouvertes

Réponses de Rémy :

- Horodatage de la réponse : pas dans le MVP. Le statut suffit pour suivre une demande.
- Suppression d'un objet : ses demandes partent avec lui, comme ses réservations aujourd'hui
  (ON DELETE CASCADE), pour rester cohérent.
- Identité de l'emprunteur : le propriétaire voit le nom d'affichage de l'emprunteur sur chaque
  demande de son objet (AC-05.5). C'est le cœur du problème : savoir à qui il prête avant
  d'accepter. Ni email ni autre donnée personnelle.
