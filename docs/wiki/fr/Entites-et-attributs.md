# Entités et attributs

## Entités créées par NovaLink

| Groupe | Entité | Rôle |
|---|---|---|
| Contrôle | Thermostat | Arrêt / Chauffe, modes, cible ; puissance en mode Manuel |
| Contrôle | Arrêter ce cycle | Termine la chauffe en cours sans changer de mode |
| Capteur | Cible | Cible en cours |
| Capteur | Allumages aujourd'hui | Attribut `total` |
| Capteur | Granulés : brûlés aujourd'hui | kg du jour, voir ses attributs ci-dessous |
| Capteur | Granulés : niveau | Niveau du réservoir en %, avec un capteur de niveau |
| Configuration | Entretien : nettoyage fait / révision faite | Remet le compteur à zéro |
| Configuration | Granulés : réservoir plein / réservoir vide | La distance du moment devient 100 % / 0 % (avec un capteur de niveau) |
| Diagnostic | Vitesse de chauffe | Montée moyenne de cycles entiers (°C/h) |
| Diagnostic | Entretien : depuis le nettoyage / depuis la révision | Heures de combustion |
| Diagnostic | Mémoire du poêle : écritures aujourd'hui | Écritures EEPROM du jour |
| Capteur binaire | Alarme du poêle | Allumé pendant une alarme ; attributs `code`, `cause`, `display` |
| Capteur binaire | Granulés : niveau bas | Avec un capteur de niveau ; attributs `level_percent`, `stock_kg` |
| Diagnostic | Entretien à faire | Nettoyage ou révision à faire ; attributs `cleaning_due`, `service_due` |
| Diagnostic | Poêle injoignable | Poêle injoignable ou état inconnu, après 15 min |
| Capteur | Granulés : énergie | kWh des granulés brûlés, jamais remis à zéro ; attribut `kwh_per_kg` |
| Diagnostic | Granulés : brûlés (total) | kg brûlés, jamais remis à zéro |

Les capteurs binaires sont expliqués dans [Alertes](Alertes-fenetres-granules-entretien#capteurs-dalerte-et-évènement),
l'énergie dans [Granulés](Alertes-fenetres-granules-entretien#énergie-des-granulés).

## Attributs du thermostat

| Attribut | Sens |
|---|---|
| `status` | Ce que fait NovaLink : Arrêt, Confort, Boost, Éco, Auto – jour, Auto – nuit, Préchauffage, Absence, Manuel, Fenêtre ouverte, Température maximale |
| `ignition_threshold` / `stop_threshold` | Seuils d'allumage et d'arrêt du moment |
| `temperature_source` | Sonde utilisée en ce moment (pièce ou poêle) |
| `room_rise` / `needed_rise` | Montée réelle de la pièce et montée nécessaire (°C/h), pendant le travail |
| `power_rates` | Montée attendue de chaque niveau mesuré (°C/h) |
| `heating_rate` | Vitesse de chauffe de cycles entiers |
| `weak_fire` | Feu faible en cours |
| `ignitions_today` | Allumages du jour |
| `period` / `period_until` | Jour, nuit ou préchauffage, et jusqu'à quand |
| `day_start` / `night_start` | Horaires |
| `day_schedule` | Entité de [planning](Planning) choisie, s'il y en a une |
| `preheat_start` / `preheat_until` | Départ prévu du préchauffage / préchauffage en cours jusqu'à |
| `preheat_strategy`, `preheat_power`, `preheat_max_power`, `preheat_rate` | Plan du préchauffage |
| `preheat_correction` / `preheats_measured` | [Correction](Prechauffage) d'après les préchauffages mesurés / leur nombre (6 au maximum) |
| `preset_target` / `target_temporary` | Cible du mode / cible changée à la main |
| `boost_until` | Fin du boost |
| `auto_away` | Absence automatique en cours |
| `min_burn_until` / `min_off_until` | Fin de la durée minimale de chauffe / du repos minimum |
| `ignition_blocked` | Plus d'essai d'allumage après des échecs |
| `window_open` | Une fenêtre met le poêle en pause |
| `regulating`, `work_threshold` | Avec TERM : vrai quand le contact est ouvert (le poêle module) ; seuil de retour en travail |

`period`, `period_until`, `day_start`, `night_start`, `power_rates` et les attributs `preheat_…` n'apparaissent
qu'en mode Auto.

## Attributs de *Granulés : brûlés aujourd'hui*

| Attribut | Sens |
|---|---|
| `total_kg` | Total brûlé |
| `burning_rate_kg_h` | Consommation en ce moment (0 quand le poêle n'est pas en travail) |
| `stock_kg` | Stock d'après le niveau (vide sans capteur de niveau) |
| `hours_left` | Heures restantes à la consommation du moment (vide sans stock ou sans consommation) |
| `last_night_kg` | Granulés brûlés pendant la dernière nuit entière en Auto |
| `night_need_kg` | Besoin prévu pour la nuit, marge de 20 % comprise |

## Attributs de *Granulés : niveau*

| Attribut | Sens |
|---|---|
| `distance_cm` | Distance mesurée en ce moment |
| `full_cm` / `empty_cm` | Distances qui valent 100 % et 0 % |
| `calibrated` | Vrai dès qu'un des deux boutons a été utilisé. L'autre valeur reste alors celle de départ |
| `learnt_percent_h` | Consommation apprise par puissance, en % par heure |
| `learnt_kg_h` | La même en kg par heure, d'après la capacité du réservoir |
| `extra_kg_h` | Ce qu'une puissance brûle de plus que la puissance mesurée juste en dessous |
| `measures` | Nombre de mesures par puissance |
| `stock_kg` | Stock : niveau × capacité |
| `capacity_kg` | Capacité du réservoir réglée |

## Diagnostics

La page de l'intégration permet de télécharger les diagnostics : réglages, état et apprentissage. Utile pour
comprendre un comportement ou signaler un problème.
