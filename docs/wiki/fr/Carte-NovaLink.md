# Carte NovaLink

NovaLink ne parle qu'aux **entités Home Assistant**. N'importe quel firmware qui les publie convient. Avec la carte
NovaLink, les entités sont trouvées automatiquement au premier réglage. Pour un autre montage, voir
[Sans carte NovaLink](Sans-carte-NovaLink).

## Entités lues ou écrites

| Rôle | Nom cherché | Obligatoire |
|---|---|---|
| Interrupteur marche/arrêt | `Stove`, `Stove on/off`, `Poêle marche-arrêt` | oui |
| Sonde du poêle | `Room temperature`, `Température ambiante` | oui |
| État du poêle | `Stove state (code)`, `Stove state`, `État du poêle (code)`, `État du poêle` | oui |
| Consigne du poêle | `Thermostat setpoint`, `Consigne thermostat` | oui |
| Niveau de puissance | `Power level`, `Niveau de puissance`, `Puissance` (trouvé au premier réglage depuis la 2.19.1) | non |
| Contact TERM | choisi à la main : `Thermostat demand` | non |
| Battement | choisi à la main : `Heartbeat` (`NovaLink heartbeat` avant le composant `novalink`) | non |

Les limites de puissance et de consigne sont lues sur les attributs `min` / `max` des nombres.

## Codes d'état Micronova

| Code | État |
|---|---|
| 0 | Éteint |
| 1 | Démarrage |
| 2 | Chargement granulés |
| 3 | Feu présent |
| 4 | Travail |
| 5 | Nettoyage brasero |
| 6 | Nettoyage final |
| 7 | Veille |
| 8 | Alarme en cours |
| 9 | Alarme en mémoire (à acquitter sur le X100 EVO ; échec d'allumage sur d'autres cartes) |
| 10 | Alarme |

Les codes 8 et 9 ne disent pas la cause. Le firmware récent publie aussi `Alarm code`, `Alarm` et `Display text`
(texte de l'écran du poêle). Depuis la version 2.17.0, NovaLink lit `Alarm code` et `Display text` pour donner la
[cause dans l'alerte](Alertes-fenetres-granules-entretien#cause-dune-alarme).

Il publie aussi le bouton `Acknowledge alarm`, qui n'agit que dans les états 8, 9 et 10. NovaLink l'utilise pour le
[bouton Acquitter](Alertes-fenetres-granules-entretien#bouton-acquitter) de la notification.

## Le battement NovaLink

- Chaque minute, NovaLink écrit dans le nombre `Heartbeat` de la carte la température sur laquelle il régule (0,1 °C
  près). C'est de la mémoire vive, pas l'EEPROM.
- Il l'envoie même quand le thermostat est à l'arrêt. Il ne l'envoie pas s'il n'a aucune température : la carte
  prend alors le relais.
- Sans battement pendant 10 min, la carte baisse la consigne du poêle à sa consigne de secours (22 °C par défaut) et
  laisse le poêle réguler (voir [Sécurités](Securites)).
- Le capteur binaire `Integration link` de la carte (`NovaLink` avant) est vrai seulement après un vrai battement.

## Protection de la carte

La protection est dans le composant ESPHome `novalink` de la carte (dépôt
[novalink-firmware](https://github.com/benbox69/novalink-firmware)). La carte ouvre aussi son contact TERM quand
NovaLink est perdu.

Les firmwares **sans** ce composant utilisaient un ancien paquet ESPHome (obsolète, plus maintenu). Sans battement
pendant 10 min, il **arrêtait** le poêle à 24 °C au lieu de baisser la consigne.

## Bon à savoir

- Quand le poêle ne répond pas, la carte publie des valeurs inconnues ; NovaLink ne fait alors rien et prévient
  après 15 min.
- Les entités propres à la carte (battement, protection, TERM) restent disponibles même quand le poêle ne répond
  pas.
- NovaLink ne lit jamais l'interrupteur marche/arrêt : seul l'état du poêle compte.
