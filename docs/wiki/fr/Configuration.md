# Configuration

Tous les réglages sont dans *Paramètres → Appareils et services → NovaLink → Configurer*. Ils sont rangés en
sections. Une valeur changée s'applique sans redémarrer Home Assistant.

## Entités du poêle

| Réglage | Rôle | Obligatoire |
|---|---|---|
| Interrupteur marche/arrêt | Allume et éteint le poêle | oui |
| Sonde d'ambiance | Température sur laquelle les modes régulent | oui |
| Sonde du poêle | Secours si la sonde d'ambiance est ailleurs ; sert aussi pour la température maximale et la consigne du poêle | non |
| État du poêle | Texte ou code Micronova | oui |
| Consigne du poêle | Thermostat interne du poêle (écrit dans son EEPROM) | oui |
| Niveau de puissance | 1 à 5 (EEPROM) | non, mais conseillé |
| Présence | `zone.home`, une personne ou un groupe, pour l'absence automatique | non |
| Demande de chauffe (TERM) | Contact relié à l'entrée TERM du poêle, voir [Contact TERM](Contact-TERM) | non |
| Température extérieure | Apprend les pertes de la maison | non |
| Température des fumées | Repère un feu faible | non |
| Battement NovaLink | Nombre de la carte, écrit chaque minute | non |
| Niveau de granulés | Distance du couvercle du réservoir aux granulés (m, cm ou mm), voir [Granulés](Alertes-fenetres-granules-entretien) | non |

## Cibles

| Mode | Défaut |
|---|---|
| Confort | 21 °C (degrés entiers) |
| Éco | 19,5 °C |
| Auto – jour | 20 °C |
| Auto – nuit | 17 °C |
| Absence | 14 °C |
| Boost | 23 °C (degrés entiers) |

## Régulation

| Réglage | Défaut | Explication |
|---|---|---|
| Auto – écart en dessous / au-dessus | 1,5 / 1,5 °C | Allumage à cible − écart, arrêt à cible + écart |
| Éco – écarts | 2 / 2 °C | Idem en Éco |
| Absence – écarts | 2 / 2 °C | Idem en Absence |
| Marge de la sonde du poêle | 5 °C | Avec une sonde de pièce : la consigne du poêle reste plus haute, pour qu'il ne module pas tout seul |
| Durée minimale de chauffe | 30 min | Pas d'arrêt sur le seuil avant (sauf si la pièce le dépasse de 1 °C) |
| Repos minimum | 30 min | Pas de nouvel allumage avant ce délai après un arrêt (ménage la bougie) |

Exemple : Auto jour à 20 °C avec 0,5 en dessous et 1,5 au-dessus → allumage à 19,5 °C, arrêt à 21,5 °C.
Plus la plage est large, moins il y a d'allumages.

## Sécurité

| Réglage | Défaut | Explication |
|---|---|---|
| Température maximale | 28 °C | Dans tous les modes : arrêt, puis pas d'allumage avant 1 °C en dessous |
| Sonde de pièce muette | 240 min | Sans aucune mesure pendant ce temps, régulation sur la sonde du poêle (0 = jamais) |
| Alerte sonde figée | 240 min | Alerte si la température ne bouge pas du tout alors que le poêle travaille (0 = jamais) |
| Échecs d'allumage permis | 2 | Après autant d'échecs de suite, NovaLink n'essaie plus |

## Contact TERM

Utilisé seulement si une *Demande de chauffe* est renseignée.

| Réglage | Défaut | Explication |
|---|---|---|
| Plage du Confort | 0,5 °C | Confort, Boost et Manuel : modulation à la cible, retour en travail à cet écart en dessous |
| Consigne du poêle avec TERM | 15 °C | Garder bas : le poêle chauffe si sa sonde **ou** le contact le demande |

## Jour et nuit

| Réglage | Défaut | Explication |
|---|---|---|
| Début du jour | 07:00 | Fin de la nuit Auto et de la nuit silencieuse |
| Début de la nuit | 22:30 | |
| Planning du jour | aucun | Facultatif : remplace les deux heures par un [planning](Planning) |
| Préchauffage | oui | Voir [Préchauffage](Prechauffage) |
| Préchauffage maximum | 120 min | Jamais plus tôt que ce délai avant le début du jour |
| Stratégie de préchauffage | Rapide | Lent, Moyen ou Rapide : puissance de départ, donc heure de départ |

## Puissance adaptative

| Réglage | Défaut | Explication |
|---|---|---|
| Puissance adaptative | oui | Voir [Puissance adaptative](Puissance-adaptative) |
| Puissance préférée | 1 | Puissance de départ tant que NovaLink ne sait pas laquelle suffit ; jamais en dessous |
| Puissance maximale | 5 | Jamais au-delà |
| Délai entre deux changements | 30 min | Fenêtre de mesure et délai minimum entre deux changements de puissance |
| Durée de chauffe visée | 3 h | La puissance est choisie pour atteindre le seuil d'arrêt dans ce délai |

## Nuit silencieuse

| Réglage | Défaut | Explication |
|---|---|---|
| Nuit silencieuse | oui | Plafonne la puissance entre le début de la nuit et le début du jour |
| Puissance maximale la nuit | 2 | |

## Boost et absence

| Réglage | Défaut | Explication |
|---|---|---|
| Durée du boost | 120 min | Retour au mode précédent ensuite |
| Absence automatique | oui | Passe en Absence quand la maison est vide (il faut une *Présence*) |
| Délai d'absence | 15 min | La maison doit rester vide aussi longtemps |

## Fenêtres ouvertes

| Réglage | Défaut | Explication |
|---|---|---|
| Fenêtres et portes | aucune | Capteurs d'ouverture qui mettent le poêle en pause |
| Délai d'ouverture | 2 min | La fenêtre doit rester ouverte aussi longtemps avant la pause |

## Granulés

Les alertes et le stock en kg demandent un [capteur de niveau](Alertes-fenetres-granules-entretien).

| Réglage | Défaut | Explication |
|---|---|---|
| Capacité du réservoir | 15 kg | Granulés dans le réservoir plein : convertit le niveau en kg |
| Alerte niveau bas | 20 % | Alerte quand le réservoir descend à ce niveau |
| Alerte de nuit | non | En Auto, au début de la nuit, alerte si le réservoir ne suffira pas jusqu'au matin |
| Énergie d'un kg de granulés | 4,8 kWh/kg | Pour le capteur [Granulés : énergie](Alertes-fenetres-granules-entretien#énergie-des-granulés) |

## Entretien

| Réglage | Défaut | Explication |
|---|---|---|
| Nettoyage toutes les | 30 h | Heures de combustion entre deux nettoyages |
| Révision toutes les | 1500 h | Ramonage, entretien |

## Alertes

*Notifications* : les entités `notify` qui reçoivent les alertes (par exemple l'application mobile). Les messages
sont dans la langue de Home Assistant. Voir [Alertes, fenêtres, granulés, entretien](Alertes-fenetres-granules-entretien).

## EEPROM du poêle

| Réglage | Défaut | Explication |
|---|---|---|
| Écritures EEPROM par jour | 20 | Consigne et puissance sont stockées dans l'EEPROM : NovaLink n'écrit plus au-delà |
