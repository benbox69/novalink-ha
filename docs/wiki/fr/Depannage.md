# Dépannage

## Où regarder

1. **Le journal** (*Journal* de Home Assistant, entité Thermostat) : chaque allumage, arrêt, changement de
   puissance, écriture EEPROM et départ de préchauffage y est noté, avec sa raison.
2. **Les attributs du thermostat** : `status`, seuils, `temperature_source`, `min_off_until`… (voir
   [Entités et attributs](Entites-et-attributs)).
3. **Les diagnostics** de l'intégration : réglages, état et apprentissage.

## Questions fréquentes

### Le poêle ne s'allume pas alors qu'il fait froid

- Le repos minimum est-il en cours (`min_off_until`) ?
- Une fenêtre est-elle ouverte (`window_open`) ?
- NovaLink a-t-il arrêté les essais après des échecs (`ignition_blocked`) ? Choisir un mode relance.
- La température maximale est-elle atteinte (`status` = Température maximale) ?
- Le thermostat est-il à l'arrêt ?
- Le budget EEPROM n'empêche pas d'allumer : il empêche seulement d'écrire consigne et puissance.

### Le poêle s'est allumé alors que la pièce est chaude

Regarder `temperature_source` : si c'est la sonde du poêle, le thermomètre de la pièce était perdu depuis plus de
10 min ou muet. NovaLink revient sur le thermomètre dès son retour et arrête la chauffe à la cible.

### La pièce reste sous la cible en Confort ou Boost

Normal sans [contact TERM](Contact-TERM) : le poêle module sur sa propre sonde, plus chaude que la pièce.

### Le poêle continue de chauffer après être revenu en Auto

En Auto, une chauffe va jusqu'au seuil d'arrêt. Le bouton *Arrêter ce cycle* l'arrête tout de suite sans quitter
Auto.

### Le préchauffage démarre trop tôt ou trop tard

Les premiers jours, NovaLink estime la puissance de départ à partir d'un autre niveau. Il se règle tout seul au
fil des mesures (voir [Préchauffage](Prechauffage)). La stratégie Lent fait partir plus tôt à petite puissance ;
Rapide, plus tard à forte puissance.

### Le thermomètre Zigbee ne se met pas à jour

Son *reporting* est souvent réglé à 1 °C ou une heure. Voir les réglages conseillés dans
[Sonde de pièce](Sonde-de-piece).

### Une alerte « feu faible » en Boost ou Confort

Corrigé depuis la version 2.12.0 : la surveillance des fumées est coupée quand le poêle module de lui-même.

### Une mesure fausse a été apprise

Une mesure isolée ne compte pas grâce à la médiane. Si plusieurs mesures sont fausses (sonde déplacée, porte
restée ouverte), désactiver l'intégration, corriger son fichier de mémoire dans `.storage`, puis la réactiver.
À faire avec précaution et une sauvegarde.

## Pièges connus

- Chaque courte perte de liaison renvoie les alertes « température maximale » et « sonde figée » si elles étaient
  actives. Sans effet sur le poêle.
- Le poêle X100 EVO publie parfois un code 223 : c'est un parasite, ignoré.
