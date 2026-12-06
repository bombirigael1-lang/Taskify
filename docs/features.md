# Fonctionnalités de MyTasks

## 1. Authentification et gestion des sessions

- **Inscription et connexion** avec validation côté client et côté serveur (Pydantic).
- **Hashage Argon2id** des mots de passe (`argon2-cffi`).
- **Jetons JWT signés (HS256)** avec expiration configurable (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- **Déconnexion sécurisée** avec révocation explicite du jeton côté backend (`revoked_tokens`).
- **Isolation stricte des données** : chaque requête vérifie la propriété des tâches et des catégories.

## 2. Gestion complète des tâches

- Création et édition via fenêtre modale dédiée.
- Champs gérés : titre, description, date limite, priorité (`Basse`, `Moyenne`, `Haute`), catégorie et statut (`À faire`, `En cours`, `Terminée`).
- Action rapide pour marquer une tâche comme terminée ou la réouvrir.
- Confirmation explicite avant toute suppression.

## 3. Catégories

- 4 catégories créées automatiquement à l'inscription : **Personnel**, **Travail**, **Études** et **Projets**.
- Création, modification (nom et couleur hexadécimale) et suppression de catégories personnalisées.
- Suppression sûre : les tâches associées restent préservées sans catégorie.

## 4. Tableau de bord et indicateurs

- Cartes de synthèse : total des tâches, terminées, en cours et en retard.
- Barre de progression calculée en temps réel.
- Panneaux dédiés aux tâches prioritaires et aux activités récentes.
- Cloche de notifications listant les tâches en retard ou arrivant à échéance le jour même.

## 5. Recherche, filtres et tri

- Recherche instantanée par titre depuis la barre supérieure.
- Filtrage combinable par catégorie, priorité et statut.
- Tri par date de création ou par date limite.

## 6. Calendrier mensuel

- Vue mensuelle en grille (lundi à dimanche) avec navigation par mois et retour à aujourd'hui.
- Visualisation directe des échéances, des tâches terminées et des retards.
- Création d'une tâche pré-remplie à la date sélectionnée et édition directe en un clic.

## 7. Paramètres utilisateur

- Modification du nom complet et de l'adresse e-mail.
- Préférences persistées en base de données : mode compact et affichage des tâches terminées dans les activités récentes.
