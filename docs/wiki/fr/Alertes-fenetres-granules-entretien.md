# Alertes, fenêtres, granulés, entretien

## Alertes

Choisir une ou plusieurs entités `notify` dans *Configurer → Alertes* (par exemple l'application mobile). Les
messages sont en français ou en anglais, selon la langue de Home Assistant. Chaque alerte n'est envoyée qu'une fois, jusqu'à ce que la
situation revienne à la normale. *Injoignable*, *État inconnu* et *Pas de température* ne sont envoyées que si le
thermostat est en marche.

| Alerte | Quand |
|---|---|
| Alarme du poêle | Code d'état 8, 9 ou 10 ; avec la [cause](#cause-dune-alarme) si la carte la publie |
| Échec d'allumage | L'allumage n'arrive jamais en travail |
| Essais arrêtés | Trop d'échecs de suite : NovaLink n'essaie plus |
| Poêle injoignable | Pas d'état du poêle depuis 15 min (puis « de retour ») |
| État inconnu | État que NovaLink ne connaît pas, depuis 15 min |
| Pas de température | Aucune température depuis 15 min pendant que le poêle chauffe |
| Sonde de pièce perdue | Régulation sur la sonde du poêle depuis 15 min |
| Feu faible | Fumées nettement plus froides que d'habitude pendant 20 min |
| Température maximale | Le poêle a été arrêté pour sécurité |
| Sonde figée | La température ne bouge pas alors que le poêle travaille (Éco, Auto, Absence) |
| Niveau de granulés bas | Le réservoir descend à 20 % (réglable) ; le message donne le niveau et les kg restants |
| Pas assez de granulés pour la nuit | En Auto, au début de la nuit (facultatif, voir [Granulés](#granulés)) |
| Nettoyage / révision | Les heures de combustion sont atteintes |
| Budget EEPROM | Le budget quotidien d'écritures est atteint |

### Cause d'une alarme

Depuis la version 2.17.0, l'alerte d'alarme donne la cause si la [carte NovaLink](Carte-NovaLink) publie les capteurs
`Alarm code` et `Display text` (texte de l'écran du poêle), sur le même appareil que l'état du poêle. NovaLink les
trouve tout seul : il n'y a rien à régler.

Depuis la version 2.19.6, la cause est lue **d'abord sur le texte de l'écran** (`MANQUE GRANULES`, `MANQUE ALLUMAGE`,
`SONDE FUMEE`), puis sur `Alarm code` si l'écran ne dit rien de connu. En effet, le X100 EVO garde l'ancien code après
un acquittement : une nouvelle alarme pouvait être lue avec la cause précédente. Ces textes sont ceux d'un poêle en
français ; dans une autre langue, seul le code sert, avec ce risque.

Les codes ci-dessous ont été mesurés sur un X100 EVO.

| `Alarm code` | Alerte | Que faire |
|---|---|---|
| 0x08 | Échec d'allumage (écran `MANQUE ALLUMAGE`) | Trémie vide, granulés qui ne descendent plus, brasero encrassé ou bougie : vider le brasero et remplir la trémie |
| 0x10 | Plus de granulés (écran `MANQUE GRANULES`, feu qui s'éteint en travail) | Remplir la trémie et vider le brasero |
| 0x01 | Sonde des fumées (écran `SONDE FUMEE`) | Vérifier la sonde et son connecteur |

- Ensuite, **acquitter l'alarme** : sur le poêle, ou avec le [bouton de la notification](#bouton-acquitter). Sur le
  X100 EVO, éteindre puis rallumer le poêle depuis Home Assistant n'acquitte pas une alarme en mémoire (code 9) :
  essai du 30 novembre.
- Après un échec d'allumage, **vider le brasero avant d'acquitter**.
- À l'allumage, le poêle ne fait pas la différence entre « plus de granulés » et « la flamme n'a pas pris ». Une
  trémie vide peut donc donner un échec d'allumage (cas du 30 novembre).
- Autre code : l'alerte cite le texte de l'écran, s'il est publié. Sans cause ni texte, elle donne seulement le code
  d'état.
- Si le [feu faiblissait](Puissance-adaptative) juste avant et que la cause est « plus de granulés » ou inconnue,
  l'alerte le dit : probablement plus de granulés.
- Un échec d'allumage qui finit en alarme avec une cause connue envoie **une seule** notification, celle de la
  cause. L'échec compte quand même dans les essais, sauf pour « plus de granulés » (depuis la 2.19.3, voir
  [Sécurités](Securites)).

### Bouton Acquitter

Depuis la version 2.18.0, toute alerte d'alarme envoyée à un téléphone avec l'**application mobile Home Assistant** porte
un bouton **Acquitter**.

> **Attention** : après un échec d'allumage, le brasero est plein de granulés. Le vider **avant** d'acquitter.

- Il faut une [carte NovaLink](Carte-NovaLink) dont le firmware récent publie le bouton `Acknowledge alarm`. Sans ce
  bouton sur la carte, la notification reste simple.
- Les autres entités `notify` reçoivent le message sans bouton.
- C'est aussi le cas de l'alerte « le feu faiblissait » depuis la 2.18.1.
- La carte n'acquitte que dans les états d'alarme (8, 9 ou 10). Si l'alarme est déjà terminée, le bouton ne fait
  rien ; le journal indique `Acknowledge from the notification: no alarm any more, nothing done`.
- Après un appui, le journal indique `Alarm acknowledged from the notification`.

### Capteurs d'alerte et évènement

Depuis la version 2.19.0, pour tes tableaux de bord et tes automatisations, sans changer les notifications :

| Capteur binaire | Allumé quand |
|---|---|
| Alarme du poêle | Code d'état 8, 9 ou 10. Attributs : `code`, `cause` (`no_ignition`, `no_pellets`, `smoke_probe` ou vide), `display` |
| Granulés : niveau bas | L'alerte de niveau bas est active (existe seulement avec un capteur de niveau) |
| Entretien à faire | Nettoyage ou révision à faire |
| Poêle injoignable | L'alerte *injoignable* ou *état inconnu* est active : après 15 min, thermostat en marche. Les coupures courtes sont ignorées |

Chaque alerte envoie aussi l'évènement `novalink_alert`, **même sans entité `notify` choisie** :

| Donnée | Contenu |
|---|---|
| `entry_id`, `name` | Le poêle |
| `type` | L'alerte : `alarm`, `ignition_failed`, `ignition_blocked`, `unreachable`, `reachable`, `low_level`, `too_hot`, … |
| `text` | La variante du message, par exemple `alarm_no_pellets` ; sinon la même valeur que `type` |
| `title`, `message` | Le titre et le texte de la notification |

Exemple de déclencheur, pour les alarmes seulement :

```yaml
triggers:
  - trigger: event
    event_type: novalink_alert
    event_data:
      type: alarm
```

Le message est alors dans `{{ trigger.event.data.message }}`.

## Fenêtres ouvertes

Choisir les capteurs d'ouverture dans *Configurer → Fenêtres ouvertes*. Une fenêtre ouverte depuis le *délai
d'ouverture* (2 min) met le poêle en pause :

- pas d'allumage ;
- arrêt dès que le poêle est dans un état stable ;
- reprise à la fermeture.

Le statut du thermostat passe à *Fenêtre ouverte*.

## Granulés

Le suivi des granulés passe par un **capteur de niveau**, facultatif : un capteur qui mesure la distance entre le
couvercle du réservoir et les granulés (en m, cm ou mm). On le choisit dans le réglage *Niveau de granulés*.
NovaLink ajoute alors le capteur *Granulés : niveau* (en %) et les boutons *réservoir plein* / *réservoir vide*.

Le stock en kg est calculé à partir du niveau : niveau × *capacité du réservoir* (réglage, 15 kg par défaut).

Sans capteur de niveau, il n'y a ni stock ni alertes sur les granulés. Seule la quantité brûlée est estimée.

Quand le couvercle est ouvert, le capteur voit plus loin : le niveau affiché est faux pendant ce temps.

**Calibrer**

- Appuyer sur les boutons de calibration avec le **couvercle fermé**.
- Avant calibration : 8 cm = 100 % et 68 cm = 0 % (23 cm donnent environ 75 %). Ce sont des valeurs de départ,
  pas des mesures de ton réservoir.
- Réservoir plein : appuyer sur *Granulés : réservoir plein*. La distance du moment devient 100 %.
- Réservoir vide : appuyer sur *Granulés : réservoir vide*. La distance du moment devient 0 %.
- Le bouton est refusé si le capteur ne donne pas de mesure, ou si plein et vide sont à moins de 5 cm l'un de
  l'autre.
- Changer la calibration ne change que le niveau affiché. Les mesures déjà apprises restent.

**Consommation apprise**

- NovaLink mesure la baisse du niveau pendant un feu stable : 45 min à 2 h à la même puissance, poêle en travail,
  sans modulation par le contact TERM. Le niveau est lu chaque minute, même s'il ne change pas ; il faut au moins
  20 lectures. Un feu plus long donne plusieurs mesures.
- Les lectures à plus de 2 cm des lectures voisines sont écartées (couvercle ouvert quelques minutes). La baisse
  est la médiane des pentes entre les lectures.
- Si des granulés sont ajoutés pendant la mesure, ou si le couvercle reste ouvert longtemps, elle est refusée.
- Pour chaque puissance, la valeur retenue est la médiane des 12 dernières mesures.
- Dès qu'une puissance a 2 mesures, une nouvelle mesure à 2,5 fois leur médiane ou plus (au-dessus ou en dessous)
  est écartée ; le journal indique `left out (far from the usual)`. Au démarrage, NovaLink retire aussi les mesures
  déjà gardées qui sont aussi loin de la médiane (à partir de 3 mesures).

Les résultats sont dans les [attributs du capteur de niveau](Entites-et-attributs). Ils sont donnés en % par heure
et en kg par heure (d'après la capacité du réservoir).

### Granulés brûlés

*Granulés : brûlés aujourd'hui* compte les granulés pendant que le poêle est en travail (ou nettoie le brasero).
Quand le contact TERM le fait moduler, il compte comme en puissance 1.

La consommation utilisée pour la puissance du moment est :

1. celle apprise pour cette puissance ;
2. sinon, une estimation à partir de la puissance mesurée la plus proche ;
3. sans aucune mesure, ou sans capteur de niveau : 0,6 / 0,9 / 1,2 / 1,5 / 1,8 kg/h pour les puissances 1 à 5.

### Énergie des granulés

Depuis la version 2.19.0, deux capteurs comptent sans jamais repartir à zéro :

- *Granulés : brûlés (total)*, en kg ;
- *Granulés : énergie*, en kWh : les kg brûlés × l'*énergie d'un kg de granulés* (*Configurer → Granulés*,
  4,8 kWh/kg par défaut, valeur approchée pour des granulés EN plus A1).

L'énergie est celle contenue dans les granulés, pas la chaleur reçue par la pièce. C'est une **estimation** : elle
vient des kg brûlés calculés ci-dessus. Le capteur convient au tableau *Énergie* de Home Assistant (avec le gaz, ou
une autre source).

Depuis la version 2.19.1, chaque kg est compté **avec la valeur réglée au moment où il brûle**. Changer le réglage ne
vaut que pour la suite : le total passé n'est jamais recalculé. Les kg comptés avant la 2.19.1 sont convertis une
seule fois, avec la valeur en place à la première lecture. L'attribut `kwh_per_kg` donne la valeur réglée en ce moment.

### Alertes sur les granulés

Les deux demandent un capteur de niveau.

- **Niveau bas** : quand le réservoir descend à 20 % (réglable). Elle peut revenir après que le niveau est remonté
  de plus de 5 points au-dessus du seuil.
- **Pas assez de granulés pour la nuit** (désactivée par défaut, réglage *Alerte de nuit*) : en Auto, au début de
  la nuit (ou au passage en Auto pendant la nuit), si le stock est inférieur au besoin jusqu'à la fin de la
  préchauffe du matin.
  - Besoin = la plus grande des deux valeurs suivantes, + 20 % : ce qu'a brûlé la dernière nuit entière, ou la
    préchauffe la plus longue (*préchauffage maximum*) à sa puissance de départ. Préchauffage désactivé : seule
    la dernière nuit compte.
  - Une nuit compte comme entière si NovaLink l'a suivie en Auto depuis le début de la nuit jusqu'au matin.

## Entretien

Les heures de combustion sont comptées pendant le feu (états 3, 4, 5).

- *Entretien : depuis le nettoyage* / *depuis la révision* : heures depuis le dernier.
- Alerte quand l'intervalle est atteint (30 h et 1500 h par défaut).
- Les boutons *Entretien : nettoyage fait* / *révision faite* remettent le compteur à zéro.
