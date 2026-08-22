# Collecte des déchets — intégration Home Assistant


## Installation via HACS

[![Ouvrez votre instance Home Assistant et ouvrez un dépôt à l'intérieur de la Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maximeblanchard&repository=ha-dechets_collecte&category=integration)


Sans passer par le bouton, ça marche aussi manuellement : **HACS > ⋮ (menu) >
Dépôts personnalisés**, collez l'URL de votre dépôt, catégorie
**Intégration**.

## Installation manuelle (sans HACS)

1. Copiez le dossier `custom_components/dechets_collecte` dans le dossier
   `config/custom_components/` de votre installation Home Assistant
   (via Samba, SSH, ou l'add-on File editor / Studio Code Server).
2. Redémarrez Home Assistant.
3. Allez dans **Paramètres > Appareils et services > Ajouter une intégration**,
   cherchez **Collecte des déchets**.

## Configuration (une entrée par type de collecte)

Ajoutez l'intégration **une première fois pour "Poubelles"**, puis
**ajoutez-la à nouveau** pour "Cartons" (le bouton "+ Ajouter une intégration"
peut être réutilisé plusieurs fois pour la même intégration).

Pour chaque entrée, on vous demande :

- **Nom** : ex. `Poubelles`, `Cartons` — sert de nom d'appareil/entités.
- **Service de notification** : liste déroulante des `notify.xxx` déjà connus
  de Home Assistant (ex. `notify.mobile_app_iphone_de_paul`). Si le service
  n'apparaît pas encore dans la liste, vous pouvez taper son nom manuellement
  (le champ accepte une valeur libre). Laissez vide si vous voulez juste
  utiliser les entités sans notification automatique.
- **Heure de vérification quotidienne** : par défaut 18:00, comme votre job
  Jenkins actuel.
- **Calendrier JSON** : collez tel quel le contenu de votre fichier
  `poubelle.json` ou `carton.json` existant. Le format est identique à celui
  de votre script :

  ```json
  {
    "janvier": [2, 6, 9, 13, 16, 20, 23, 27, 30],
    "fevrier": [3, 6, 10, 13, 17, 20, 24, 27],
    ...
  }
  ```

## Mise à jour chaque année

Sur l'entrée déjà créée (ex. "Poubelles"), cliquez sur **Configurer**
(l'icône ⚙️) : vous retrouvez le même formulaire, pré-rempli. Collez le
nouveau JSON de l'année suivante et validez — l'intégration se recharge
automatiquement, plus besoin de toucher à un fichier sur un serveur.

## Ce que ça crée

Pour chaque type de collecte :

- `binary_sensor.<nom>_collecte_demain` — `on` si la collecte a lieu demain.
- `sensor.<nom>_prochaine_collecte` — date de la prochaine collecte.

Ces entités peuvent être utilisées librement dans vos dashboards ou dans
d'autres automatisations, en plus de la notification automatique.

## Notification automatique

À l'heure configurée, si la collecte a lieu demain, l'intégration appelle
directement le service `notify.xxx` choisi avec un message du type :

> 🗑️ Demain : collecte « Poubelles »

Un event `dechets_collecte_collecte` est aussi émis (avec `type` et `date`
en attributs), pour compatibilité avec d'anciennes automatisations basées
sur le event du script Node d'origine.

## Tester sans attendre l'heure programmée

Un service est disponible : **Outils de développement > Actions**,
cherchez `dechets_collecte.verifier`. Il relance immédiatement la
vérification (et la notification si applicable) pour tous les types
configurés.


## Compatibilité

Écrit pour une version récente de Home Assistant (2024.x et plus, pour les
sélecteurs `TimeSelector`/`SelectSelector` avec valeur libre). L'icône
locale nécessite HA 2026.3+. Si vous êtes sur une version plus ancienne,
dites-le moi et j'adapterai le config flow.
