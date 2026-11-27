# Préchauffage

En Auto, le préchauffage allume le poêle avant le début du jour, pour que la pièce soit à la **cible du jour à
l'heure du jour**.

## Quand il démarre

```
départ = début du jour − (cible du jour − pièce) / montée attendue − 15 min d'allumage
```

- Jamais plus tôt que le *préchauffage maximum* avant le début du jour.
- Seulement s'il manque au moins 0,5 °C.
- Il allume tout de suite, sans attendre le seuil d'allumage de la nuit.

L'heure prévue change pendant la nuit : plus la pièce refroidit, plus elle avance. Le thermostat l'affiche dans
`preheat_start`, avec la puissance (`preheat_power`) et la montée attendue (`preheat_rate`). Le calcul est écrit
dans le journal au moment du départ.

## Stratégie

La stratégie fixe la puissance de départ, donc l'heure de départ :

| Stratégie | Démarre en | Peut monter jusqu'à |
|---|---|---|
| Lent | puissance 1 | 3 |
| Moyen | puissance 2 | 4 |
| Rapide (défaut) | puissance 3 | 5 |

La *puissance maximale* s'applique toujours ; la nuit silencieuse, non.

La stratégie demande l'entité *Niveau de puissance* et la puissance adaptative. Sans elles, le préchauffage ne
choisit pas la puissance, et la nuit silencieuse la plafonne toujours.

## Pendant le préchauffage

Tant que la cible du jour n'est pas atteinte, après chaque *délai entre deux changements*, NovaLink monte d'un niveau
si la pièce va être en retard. Il ne descend pas (sauf pour respecter la puissance maximale). Pas de hausse à moins
de 2 °C de la température maximale.

**Cible atteinte avant le début du jour** : NovaLink revient tout de suite à la *puissance préférée* (dans les limites
du poêle et de la puissance maximale). Le poêle continue de chauffer et la pièce monte doucement vers le seuil
d'arrêt, au lieu de le dépasser avant le réveil. À partir du début du jour, les règles normales d'Auto s'appliquent.

Seules les vraies mesures comptent (de moins de 10 min). Une valeur répétée par le thermomètre ne compte qu'après
2 min : certains renvoient l'ancienne valeur juste avant la nouvelle.

## Montée attendue

C'est la montée apprise pour la puissance de départ, avec la température extérieure du moment (voir
[Puissance adaptative](Puissance-adaptative)). Tant que cette puissance n'a pas 3 mesures, elle est estimée à
partir du niveau le plus proche. Tant qu'aucun niveau n'est mesuré, c'est la vitesse de chauffe de cycles entiers. Comme elle compte déjà l'allumage, les 15 min ne
sont alors pas ajoutées.

Les premiers matins, l'heure de départ peut donc être trop tôt ou trop tard. Elle se règle d'elle-même au fil des
mesures.

### Correction d'après les préchauffages passés

Une pièce froide chauffe plus vite que pendant le travail régulier, d'où viennent les montées apprises. Depuis la
version 2.15.0, NovaLink mesure donc aussi chaque préchauffage :

- il compare la montée réelle à la montée attendue, depuis l'allumage (moins les 15 min d'allumage, quand elles sont
  comptées) jusqu'à la cible, ou jusqu'au début du jour ;
- la médiane des 6 derniers rapports corrige la montée attendue des préchauffages suivants, donc leur heure de
  départ ;
- chaque rapport est limité entre 0,5 et 2.

Un préchauffage n'est pas mesuré si la puissance, le mode ou une fenêtre ont changé pendant ce temps (par exemple
une puissance montée parce que la pièce était en retard), ni si la pièce a gagné moins de 1 °C.

Le thermostat affiche la correction (`preheat_correction`, 1 sans mesure) et le nombre de préchauffages mesurés
(`preheats_measured`). `preheat_rate` tient déjà compte de la correction.

### Exemple réel (26 novembre)

- La nuit, la pièce est descendue à 17,9 °C, 7 °C dehors ; cible du jour 20 °C à 7 h 30.
- La puissance 3 n'avait qu'une mesure : NovaLink l'a estimée à partir de la puissance 2, à 0,85 °C/h.
- Départ à 4 h 46, cible atteinte à 6 h 14 : 1 h 16 trop tôt. La vraie montée était proche de 1,9 °C/h au
  début.
- Le matin même, NovaLink a appris la puissance 3 (1,16 °C/h en médiane). Le calcul pour le lendemain donnait un
  départ environ 40 min plus tard.
- La pièce était à 20 °C à 6 h 14 et le poêle a continué en puissance 3 : 21,5 °C à 7 h 30. La règle du retour à la
  puissance préférée, une fois la cible atteinte, vient de ce matin-là (version 2.13.0).
- Le lendemain (27 novembre), la pièce est montée de 1,75 °C/h en puissance 3 depuis 17,1 °C, au lieu des
  1,14 attendus : 20 °C atteints 52 min trop tôt. La correction d'après les préchauffages passés vient de là.
