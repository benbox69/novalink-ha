# Planning détaillé

Par défaut, le mode [Auto](Modes) a une seule heure de *début du jour* et une seule heure de *début de la nuit*, les
mêmes tous les jours. Depuis la version 2.19.0, le réglage **Planning du jour** les remplace par un vrai planning.

La règle est simple :

- **dans un créneau** = jour (cible de jour) ;
- **hors créneau** = nuit (cible de nuit).

Le planning ne change pas les températures : il y en a toujours deux, celles des réglages. Il suit aussi le reste
d'Auto : le [préchauffage](Prechauffage) vise le début du prochain créneau, et la nuit silencieuse et l'alerte
« pas assez de granulés pour la nuit » suivent le planning. Il ne sert qu'en Auto, sauf la nuit silencieuse, qui
vaut aussi dans les autres modes (sauf Manuel).

## Quel outil choisir

| Besoin | Outil |
|---|---|
| Des horaires **différents selon les jours** (semaine, mercredi, week-end) | L'aide **Planning** de Home Assistant |
| Les mêmes horaires tous les jours, ou tu utilises déjà Scheduler | **Scheduler** (ou l'aide Planning) |

NovaLink n'accepte qu'**une seule** entité de planning. Avec Scheduler, un planning a les mêmes créneaux pour tous
ses jours : pour des horaires différents le week-end, il faudrait deux plannings, donc deux entités. Utilise alors
l'aide Planning.

## Avec l'aide Planning de Home Assistant

Rien à installer.

1. *Paramètres → Appareils et services → Entrées* (ou *Aides*) → *Créer une entrée* → **Planning**.
2. Donner un nom, par exemple *Chauffage jour*.
3. Dans la grille de la semaine, dessiner les créneaux où tu veux la **température de jour**. Chaque jour peut avoir
   ses créneaux, et plusieurs.
4. Choisir ce planning dans NovaLink (voir [plus bas](#relier-le-planning-à-novalink)).

Exemple : en semaine, 6 h – 8 h puis 17 h – 22 h 30 ; le week-end, 8 h – 23 h.

Hors créneau, l'aide est éteinte : c'est la **nuit**. L'éteindre n'est donc pas un retour aux heures fixes.

## Avec Scheduler

Scheduler est fait de deux modules à installer avec HACS :
[scheduler-component](https://github.com/nielsfaber/scheduler-component) (l'intégration) et
[scheduler-card](https://github.com/nielsfaber/scheduler-card) (la carte). Suivre leurs pages : après l'installation,
il faut redémarrer Home Assistant, **ajouter l'intégration Scheduler**, puis ajouter la carte à un tableau de bord.
Les noms des boutons peuvent changer d'une version à l'autre.

### Une action qui ne touche à rien

Scheduler demande une action pour chaque créneau. NovaLink n'a besoin que des **horaires** : donne au créneau une
action sans effet.

1. Créer une entrée de type **Interrupteur** (*input_boolean*), par exemple *Créneau chauffage*. Rien d'autre ne
   doit l'utiliser.
2. L'autoriser dans la carte si elle n'apparaît pas (éditeur de la carte, ou en YAML) :

```yaml
type: custom:scheduler-card
include:
  - input_boolean.creneau_chauffage
```

> **Ne pas** choisir une action sur le thermostat NovaLink pour ces créneaux. Choisir un mode remet NovaLink en
> marche, annule une cible temporaire et sort d'une Absence.

### Créer le planning

1. Dans la carte, **add item**.
2. Choisir *Créneau chauffage* et l'action « allumer ».
3. Choisir les jours : *Every day* (tous les jours).
4. Pour plusieurs créneaux dans la journée, utiliser le **schéma horaire** (*time scheme*) : la journée est coupée
   en tranches avec les boutons **+** / **−** et les repères à déplacer.
5. Donner l'action **seulement aux tranches de jour**. Les tranches de nuit restent **sans action** : une tranche
   avec une action, quelle qu'elle soit, compte comme du **jour**.
6. Donner un nom (dans les options) et enregistrer.

Il faut des créneaux avec une **heure de début et de fin**. Une heure seule ne donne qu'un créneau d'une minute.

> **Attention aux jours non cochés** : un jour qui n'est pas dans le planning n'a aucun créneau. Il reste donc **en
> nuit toute la journée**. Avec *Workdays* (jours ouvrés) seulement, tout le week-end est à la température de nuit.

Scheduler crée une entité `switch.schedule_…` : c'est elle qu'on choisit dans NovaLink.

- Planning **désactivé** (interrupteur éteint) ou indisponible : NovaLink revient aux heures fixes des réglages.
- Pratique pour des vacances : on le désactive, sans rien changer dans NovaLink.

## Relier le planning à NovaLink

*Configurer → Jour et nuit → **Planning du jour*** : choisir l'aide Planning ou l'interrupteur Scheduler.

- *Début du jour* et *Début de la nuit* restent utiles : ils reprennent la main si le planning ne répond pas.
- En Auto, l'attribut `day_schedule` du thermostat donne l'entité utilisée, `period` dit jour, nuit ou préchauffage,
  et `period_until` donne le prochain changement. Les attributs `day_start` et `night_start` restent les heures fixes.

**Conseil** : évite les coupures courtes entre deux créneaux. Après un arrêt, le poêle nettoie son brasero puis
attend le *repos minimum* : une coupure d'une heure ne fait guère économiser et peut ajouter un allumage.

## Programmer des modes avec Scheduler

Scheduler peut aussi agir sur le thermostat NovaLink, avec ou sans planning du jour : par exemple passer en
**Absence** le matin et revenir en **Auto** l'après-midi. Il faut ajouter `climate.…` (ton thermostat NovaLink) à la
carte, puis choisir l'action de changement de mode.

À savoir :

- Choisir un mode **remet NovaLink en marche** s'il était à l'arrêt. Pour l'éviter, ajouter dans Scheduler une
  condition : le thermostat est sur *Chauffe*. La carte indique que la condition n'est vérifiée qu'au moment de
  l'action.
- Avec un schéma horaire, Scheduler **rejoue l'action du créneau en cours** après un redémarrage de Home Assistant,
  ou quand on modifie ou réactive le planning. Un choix fait à la main entre-temps est alors remplacé.
- Une **température** programmée hors mode Manuel est **temporaire** : elle disparaît quand le poêle s'éteint, au
  changement de mode et, en Auto, au passage jour ↔ nuit (voir [Modes](Modes)). Elle est refusée quand NovaLink est
  à l'arrêt. Ce n'est donc pas un bon moyen de faire un planning de températures.
