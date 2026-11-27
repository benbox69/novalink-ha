# Contact TERM

> **Pas encore essayé sur un vrai poêle.** Cette page décrit le fonctionnement prévu.

## Le problème sans TERM

Sans TERM, le poêle décide seul quand moduler, d'après **sa propre sonde**. En Confort, Boost et Manuel, NovaLink ne
peut qu'écrire la cible dans la consigne du poêle. Comme la sonde du poêle est chaude, le poêle module trop tôt et
la pièce reste plus froide que la cible.

## Ce que fait le contact

L'entrée TERM du poêle reçoit normalement un thermostat d'ambiance. La carte NovaLink la pilote (borne J4) :

| Contact | Interrupteur dans Home Assistant | Le poêle |
|---|---|---|
| Fermé | allumé | travaille |
| Ouvert | éteint | module (puissance minimale) |

Le poêle chauffe quand **sa sonde ou le contact** le demande. NovaLink garde donc la consigne du poêle basse
(*Consigne du poêle avec TERM*, 15 °C par défaut), écrite une seule fois : changer de cible n'écrit plus rien dans
l'EEPROM.

## Selon le mode

- **Confort, Boost et Manuel** régulent alors sur la **sonde de pièce** : contact ouvert à la cible, refermé à *cible −
  plage du Confort* (0,5 °C par défaut).
- **Éco, Auto et Absence** gardent le contact fermé : c'est l'allumage et l'arrêt qui régulent.
- **Arrêt** et **fenêtre ouverte** ouvrent le contact.
- Au plus un changement du contact toutes les **5 minutes**.

## Si Home Assistant s'arrête

- La sonde du poêle reste le secours : il chauffe au plus jusqu'à la consigne basse.
- La carte NovaLink ouvre le contact quand le battement NovaLink est perdu (composant `novalink`).
- Si le mode STAND-BY du poêle est activé, une ouverture longue l'éteint.

## Réglage

*Configurer → Entités du poêle → Demande de chauffe (TERM)* : choisir l'interrupteur de la carte
(`Thermostat demand`). Puis, section **Contact TERM**, ajuster la plage du Confort et la consigne basse.
