# Installation

## Ce qu'il faut

**Indispensable** – quatre entités du poêle dans Home Assistant :

| Rôle | Exemple avec la carte NovaLink |
|---|---|
| Interrupteur marche/arrêt | `Stove` (ou `Poêle marche-arrêt`) |
| Température sur laquelle réguler | `Température ambiante` (sonde du poêle) ou un thermomètre de la pièce |
| État du poêle (texte ou code Micronova) | `État du poêle (code)` |
| Consigne du poêle (nombre) | `Consigne thermostat` |

**Conseillé** :

- le **niveau de puissance** (nombre 1–5) : sans lui, pas de puissance adaptative ni de nuit silencieuse ;
- un **thermomètre dans la pièce**, loin du poêle : voir [Sonde de pièce](Sonde-de-piece) ;
- une **température extérieure** (station météo, intégration météo…) : NovaLink apprend alors les pertes de la maison ;
- la **température des fumées** : NovaLink repère un feu qui faiblit ;
- le **battement NovaLink** de la carte : si Home Assistant ne répond plus, la carte baisse la consigne du poêle et le
  laisse réguler.

## Installer

**Avec le Marketplace, en un clic** (Home Assistant 2026.11 ou plus récent ; avant, mêmes étapes avec HACS) :

[![Ouvrir dans le Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=benbox69&repository=novalink-ha&category=integration)

Le bouton ouvre NovaLink dans le Marketplace de ton Home Assistant. Ajoute le dépôt, télécharge **NovaLink** et redémarre
Home Assistant. Ajoute ensuite l'intégration :

[![Ajouter l'intégration NovaLink](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=novalink)

**Avec le Marketplace, sans le bouton** (HACS avant 2026.11) :

1. Ajouter le dépôt personnalisé `https://github.com/benbox69/novalink-ha`, de type *Intégration*.
2. Installer **NovaLink**.
3. Redémarrer Home Assistant.

**À la main** :

1. Copier le dossier `custom_components/novalink/` dans `/config/custom_components/`.
2. Redémarrer Home Assistant.

Ensuite : *Paramètres → Appareils et services → Ajouter une intégration → NovaLink*.

## Premier réglage (deux écrans)

1. **Entités du poêle.** Si une carte NovaLink est présente, les quatre entités sont déjà remplies. On peut aussi
   donner un nom au poêle (nom de l'appareil et de ses entités). Autre montage : voir
   [Sans carte NovaLink](Sans-carte-NovaLink).
2. **Premier mode, cibles et horaires.** Le premier mode s'applique **dès la validation** : NovaLink peut allumer ou
   éteindre le poêle tout de suite. Avec *Arrêt*, NovaLink n'allume jamais le poêle, mais il **l'éteint** s'il est en
   travail ou en veille.

Tout le reste a une valeur par défaut, à ajuster ensuite dans *Configurer* (voir [Configuration](Configuration)).

## Plusieurs poêles

Ajouter NovaLink une fois par poêle : chacun a son nom, ses réglages et sa mémoire. Un même poêle ne peut pas être
piloté deux fois (NovaLink refuse une entité déjà utilisée).

## Changer une entité plus tard

- *Configurer* → section **Entités du poêle** : NovaLink se recharge, sans redémarrer Home Assistant.
- Ou *Reconfigurer* pour les quatre entités indispensables.

Changer de thermomètre de pièce garde ce qui a été appris (voir [Sonde de pièce](Sonde-de-piece)).

## Désinstaller

1. *Paramètres → Appareils et services → NovaLink → ⋮ → Supprimer*. NovaLink arrête de piloter le poêle et oublie
   ce qu'il a appris.
2. Retirer les fichiers : *Marketplace → NovaLink → Supprimer*, ou effacer le dossier `custom_components/novalink/`.
3. Redémarrer Home Assistant.

En partant, NovaLink ne change rien : le poêle reste dans son état, avec la même consigne et la même puissance, et le
contact TERM reste comme il est. Vérifie-les et remets les valeurs voulues.

Avec la carte NovaLink : couper aussi *Protection without NovaLink* sur la carte. Sinon la protection, si elle est
armée (la carte a déjà reçu un battement), continue d'agir : consigne du poêle baissée à 22 °C (si elle est plus
haute) et contact TERM ouvert. Voir [Sécurités](Securites).
