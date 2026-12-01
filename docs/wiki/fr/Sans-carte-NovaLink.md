# Sans carte NovaLink

NovaLink ne parle qu'aux **entités Home Assistant**. La [carte NovaLink](Carte-NovaLink) n'est donc pas
obligatoire : par exemple, un montage ESPHome avec le composant
[`micronova`](https://esphome.io/components/micronova/) peut suffire.

> NovaLink est développé avec la carte NovaLink, sur un X100 EVO. Cette page décrit ce que le code reconnaît ; un
> montage `micronova` seul n'a pas été essayé avec NovaLink.

## Le matériel et ESPHome

Suivre la [page ESPHome](https://esphome.io/components/micronova/) pour le montage, le câblage et la
configuration. Elle prévient que le protocole n'est pas documenté, que les adresses et la marche/arrêt peuvent
différer d'une carte de poêle à l'autre, et que l'on utilise le composant à ses risques. Vérifie les valeurs lues et
chaque commande sur ton poêle **avant** de laisser NovaLink le piloter.

## Les entités trouvées automatiquement

Au premier réglage, NovaLink remplit les quatre entités indispensables si elles portent les noms de l'exemple
ESPHome :

| Rôle | Nom dans l'exemple ESPHome | Type |
|---|---|---|
| Interrupteur marche/arrêt | `Stove on-off switch` | `switch` |
| État du poêle | `Stove status` | `text_sensor` |
| Consigne du poêle | `Thermostat temperature` | `number` |
| Température | `Room temperature` | `sensor` |

Depuis la version 2.19.1, le **niveau de puissance** (`Power level`, un `number`) est aussi trouvé et gardé, sans
apparaître sur l'écran des quatre entités. Il faut qu'il soit sur le même appareil et que l'état du poêle validé soit
celui qui a été trouvé. Il est conseillé : sans lui, pas de puissance adaptative ni de nuit silencieuse.

- Il faut au moins l'interrupteur et l'état du poêle **sur le même appareil**.
- Les entités désactivées, ou déjà utilisées par un autre poêle dans NovaLink, sont ignorées.
- Les textes d'état d'ESPHome sont compris.
- Avec d'autres noms, il suffit de choisir les entités à la main.

## À choisir à la main

Après l'ajout, dans *Configurer → Entités du poêle* :

- **Niveau de puissance**, s'il n'a pas été trouvé au premier réglage (autre nom, ou installation faite avant la
  2.19.1).
- **Température des fumées** (`Fumes temperature`) : NovaLink repère alors un feu qui faiblit.

Un [thermomètre dans la pièce](Sonde-de-piece) et une température extérieure restent conseillés.

## Ce qui manque sans la carte

Avec le composant `micronova` seul :

- **pas de protection si Home Assistant ne répond plus** : pas de battement, pas de consigne de secours. En Éco, Auto
  et Absence, NovaLink règle la consigne du poêle **haut** pour décider lui-même quand l'arrêter. Si Home Assistant
  tombe pendant une chauffe, le poêle peut donc continuer à chauffer avec cette consigne. Il ne reste que ses
  sécurités d'origine ;
- pas de [contact TERM](Contact-TERM) fourni ;
- pas de [cause d'alarme](Alertes-fenetres-granules-entretien#cause-dune-alarme) ni de
  [bouton Acquitter](Alertes-fenetres-granules-entretien#bouton-acquitter) : l'alarme s'acquitte sur le poêle.

NovaLink écrit la consigne et la puissance dans la mémoire du poêle (EEPROM), dont le nombre d'écritures est limité.
Son [budget quotidien](Securites) s'applique aussi sans la carte.
