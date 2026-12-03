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
