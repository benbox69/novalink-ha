# Sécurités

Le poêle garde toutes ses sécurités d'origine. NovaLink et la carte en ajoutent.

## Dans NovaLink

### Ne jamais couper au mauvais moment

- NovaLink n'arrête le poêle de lui-même qu'en **travail (4)** ou en **veille (7)**. Jamais pendant l'allumage, un
  nettoyage du brasero ou le nettoyage final.
- Exceptions pendant l'allumage (1 à 3) : le bouton *Arrêter ce cycle*, ou le thermostat mis à l'arrêt (30 s
  après, pour qu'un appui corrigé aussitôt ne change rien).
- Au plus un ordre marche/arrêt toutes les **3 minutes**.

### Ménager la bougie et le brasero

- **Repos minimum** (30 min) après l'arrêt complet avant un nouvel allumage.
- **Sortie d'alarme** (depuis la 2.17.1) : une fois l'alarme acquittée, le repos minimum compte à partir du **début de
  l'alarme**, puisque le poêle est arrêté depuis. Après une longue alarme, il n'y a donc plus d'attente une fois le
  poêle éteint. Le journal indique `Alarm acknowledged`. Si Home Assistant a redémarré pendant l'alarme, le repos
  compte à partir de l'arrêt.
- **Alarme « plus de granulés »** (depuis la 2.19.3, avec la [cause d'alarme](Alertes-fenetres-granules-entretien#cause-dune-alarme)) :
  si le poêle fait son nettoyage final après l'acquittement, NovaLink peut le rallumer **dès la fin de ce nettoyage**.
  S'il repasse directement à l'arrêt, sans nettoyage, le repos minimum entier s'applique, à partir de l'acquittement.
  Depuis la 2.19.5, la cause est lue pendant l'alarme et gardée jusqu'à l'acquittement : la règle vaut aussi avec une
  carte qui efface son code d'alarme à ce moment-là, ou qui le publie un peu après l'état.
- **Durée minimale de chauffe** (30 min) avant un arrêt sur le seuil, sauf si la pièce le dépasse de 1 °C.
- **Échecs d'allumage** : après 2 échecs de suite, NovaLink n'essaie plus (les granulés s'accumuleraient dans le
  brasero) et prévient. Choisir un mode relance les essais. Ne comptent pas : un allumage arrêté depuis Home
  Assistant, ni, une fois de suite, une coupure dans les 5 premières minutes sans alarme (arrêt au panneau), ni un allumage arrêté par le poêle pour « plus
  de granulés ». Si la cause n'arrive qu'après le début de l'alarme, l'échec déjà compté est retiré (depuis la 2.19.6) ;
  le journal indique `Ignition stopped by the stove: no pellets (not counted as a failure)`. La notification d'échec,
  elle, a pu déjà partir.

### Température maximale

28 °C par défaut, dans **tous** les modes, Manuel compris. La plus chaude de la sonde de pièce et de la sonde du
poêle compte. Le poêle est arrêté et ne se rallume pas avant 1 °C en dessous.

### Sonde suspecte

- Alerte si la température ne bouge pas du tout pendant 4 h alors que le poêle travaille (Éco, Auto, Absence).
- Sonde de pièce perdue ou muette : voir [Sonde de pièce](Sonde-de-piece).

### Mémoire du poêle (EEPROM)

La consigne et la puissance sont écrites dans l'EEPROM du poêle, qui s'use à chaque écriture.

- Écriture seulement si la valeur change, au plus une fois par minute et par valeur.
- Budget quotidien : 20 écritures par défaut (capteur *Mémoire du poêle : écritures aujourd'hui*).
- Une consigne n'est écrite qu'après 30 s sans changement : plusieurs appuis sur + / − coûtent une écriture.
- Le passage jour / nuit ne réécrit jamais la consigne ; pendant une chauffe, la puissance monte d'un niveau à la fois.
- Une valeur que le poêle n'a pas gardée est réécrite après 1 min, 10 min, puis chaque heure.
- Chaque écriture est notée dans le journal.

### Données douteuses

- Un code d'état hors de 0–10 est un parasite de la liaison : ignoré.
- Entités du poêle indisponibles : aucune action, alerte après 15 min.
- Les valeurs envoyées restent dans les limites des entités (puissance, consigne).

## Dans la carte NovaLink

La carte protège le poêle **même sans Home Assistant**. Elle n'allume jamais le poêle. Sa seule écriture dans l'EEPROM du poêle est la
consigne de secours.

| Protection | Défaut | Quand |
|---|---|---|
| Température maximale | 30 °C à la sonde du poêle | Toujours |
| Consigne de secours (*Fallback setpoint*) | 22 °C | Après 10 min sans battement de NovaLink |
| Arrêt si NovaLink et sonde du poêle perdus | – | Après 10 min de chaque, en travail ou en veille |

### Consigne de secours

Sans battement de NovaLink depuis 10 min, la carte ne coupe pas le poêle. Elle :

- baisse la consigne du poêle à la *consigne de secours* (réglage *Fallback setpoint* de la carte, 22 °C par défaut),
  seulement si la consigne du poêle est plus haute : elle ne la monte jamais ;
- fait au plus 3 essais, à 3 min d'intervalle, puis laisse la consigne comme elle est ;
- ouvre le contact TERM ;
- laisse le poêle réguler lui-même.

*Last protection* affiche alors `Fallback setpoint: NovaLink lost`. Au retour, NovaLink réécrit la consigne si sa
régulation en demande une autre.

### À savoir

- Les protections liées à la perte de NovaLink ne s'arment qu'après le **premier battement jamais reçu**. Une carte
  utilisée sans l'intégration n'applique que la température maximale.
- La température maximale et l'arrêt « NovaLink et sonde perdus » n'agissent qu'en travail (4) ou en veille (7).
- Quand la liaison avec le poêle revient, la carte attend 2 min avant d'agir pour un battement perdu.
- L'interrupteur *Protection without NovaLink* désactive la consigne de secours et l'arrêt « NovaLink et sonde
  perdus ». La température maximale reste active.

Voir [Carte NovaLink](Carte-NovaLink).

## Qui fait quoi

| | Carte | NovaLink |
|---|---|---|
| Température maximale | arrêt à 30 °C (sonde du poêle) | arrêt à 28 °C, pas d'allumage avant 1 °C en dessous |
| Home Assistant perdu | consigne du poêle baissée à 22 °C après 10 min | – |
| Jamais d'arrêt pendant l'allumage ou un nettoyage | oui | oui (sauf arrêt demandé) |
| Échecs d'allumage | – | plus d'essai après 2 |
| Repos minimum, durée minimale | – | oui |
| Écritures EEPROM | limite par 24 h | 20 par jour |
