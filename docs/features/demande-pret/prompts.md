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
