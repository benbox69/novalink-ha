# Modes

NovaLink est un thermostat : *Arrêt* ou *Chauffe*, et un mode (preset). Choisir un mode quand NovaLink est à
l'arrêt le remet en marche.

Deux familles de modes :

- **Modes à plage** (Éco, Auto, Absence) : NovaLink allume à *cible − écart en dessous* et éteint à
  *cible + écart au-dessus*. Entre les deux, le poêle chauffe à fond de la puissance choisie.
- **Modes régulés par le poêle** (Confort, Boost, Manuel) : le poêle reste allumé et module tout seul autour de la
  cible. Sans contact TERM, c'est **sa propre sonde** qui décide (voir plus bas).

## Éco

Une cible et une plage (2 °C de chaque côté par défaut).

## Auto

Comme Éco, avec une cible de **jour** et une cible de **nuit**. Au passage à la nuit, la cible baisse et le poêle
s'arrête au seuil de nuit. Avant le jour, le [préchauffage](Prechauffage) démarre assez tôt pour être à la cible
du jour à l'heure.

Pour des horaires différents selon les jours, voir le [planning détaillé](Planning).

## Absence

Comme Éco, avec une cible basse (14 °C par défaut).

- **Automatique** : avec une entité *Présence*, NovaLink passe en Absence quand la maison est vide depuis le *délai
  d'absence*, et revient au mode précédent au retour.
- **À la main** : une Absence choisie à la main n'est jamais annulée par un retour.

## Confort

Le poêle reste allumé et régule sur sa cible (degrés entiers). Sans TERM, NovaLink écrit la cible dans la consigne
du poêle, et le poêle module sur **sa sonde**, qui est près du poêle : la pièce peut être plus froide que la cible.

## Boost

Un Confort temporaire, plus chaud (23 °C par défaut), pendant la *durée du boost*, puis retour au mode précédent.

## Manuel

On choisit la cible **et** la puissance (le réglage « ventilation » du thermostat, nommé *Puissance*, 1 à 5,
présent seulement dans ce mode et avec l'entité *Niveau de puissance*). Le poêle reste allumé et régule. Pas de puissance adaptative ni de nuit silencieuse. Les deux choix
sont mémorisés ; en quittant Manuel, la puissance d'avant revient. Fenêtres, absence automatique, alertes et budget
EEPROM s'appliquent toujours.

**Réglage sur le poêle** (depuis la 2.17.2) : en Manuel, une puissance ou une consigne changée sur le panneau du poêle
devient ton choix. Le thermostat l'affiche (*Puissance* ou cible), et NovaLink ne remet plus l'ancienne valeur.

- Le journal indique `Power N set on the stove: kept in Manual` ou `Setpoint N °C set on the stove: kept in Manual`.
- Tout changement que NovaLink n'a pas écrit lui-même compte, par exemple aussi un changement fait directement sur les
  entités de la carte.
- La consigne n'est reprise que **sans** [contact TERM](Contact-TERM). Avec TERM, la consigne du poêle appartient à
  NovaLink ; la puissance est toujours reprise.
- Un changement fait pendant que Home Assistant est arrêté ou redémarre n'est pas repris.

## Nuit silencieuse

Option valable dans tous les modes sauf Manuel : la puissance est plafonnée (2 par défaut) entre le début de la nuit
et le début du jour. Avec la puissance adaptative, le préchauffage n'en tient pas compte.

## Cible changée depuis le thermostat

Dans les modes autres que Manuel, une cible changée avec les boutons + / − est **temporaire**. La cible des
réglages revient :

- quand le mode change (choisir à nouveau le même mode l'annule aussi) ;
- quand NovaLink est mis à l'arrêt ;
- quand le poêle s'éteint (fin du cycle) ;
- en Auto, au passage jour ↔ nuit.

L'attribut `target_temporary` du thermostat indique une cible temporaire.

## Bouton « Arrêter ce cycle »

Termine la chauffe en cours **sans changer de mode** (un Boost se termine aussi).

- En Auto, Éco et Absence, le poêle se rallumera normalement au seuil d'allumage.
- En Confort et Manuel, il se rallumera après le repos minimum.
- Pendant un nettoyage du brasero, l'arrêt attend le retour en travail.

Exemple : on est passé en Boost puis revenu en Auto ; le poêle continuerait jusqu'à 21,5 °C. Le bouton l'arrête
tout de suite, et Auto reprend la main.

## Thermostat à l'arrêt

*Arrêt* éteint le poêle (en travail ou en veille) et NovaLink ne le rallume plus. NovaLink reste actif : il envoie
toujours le battement à la carte et surveille le poêle. Couper le thermostat **pendant l'allumage** arrête aussi le
poêle, 30 s plus tard (un appui corrigé aussitôt ne change rien).
