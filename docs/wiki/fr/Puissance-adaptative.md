# Puissance adaptative

Idée : **chauffer fort et court** plutôt que faiblement et longtemps. NovaLink choisit la plus petite puissance
qui atteint le but dans la *durée de chauffe visée* (3 h par défaut).

- En Éco, Auto et Absence, le but est le **seuil d'arrêt**.
- En Confort et Boost (régulés par le poêle), le but est la **cible**.
- En Manuel, pas de puissance adaptative : c'est toi qui choisis.

Il faut l'entité *Niveau de puissance*.

## À chaque allumage

En Éco, Auto et Absence, NovaLink part de la *puissance préférée*, ou plus haut si les degrés manquants, la température extérieure et la
durée visée le demandent. Jamais en dessous de la puissance préférée.

Un niveau jamais mesuré est estimé à partir du plus proche (chaque niveau apporte environ 20 % de la puissance 1
en plus). NovaLink essaie au plus un niveau au-dessus de ce qui a déjà été mesuré (ou de la puissance préférée).

En Confort et Boost, il garde la puissance en cours à l'allumage, puis l'ajuste pendant la chauffe.

## Pendant la chauffe

Après chaque *délai entre deux changements*, NovaLink compare la montée réelle de la pièce à celle qu'il faudrait
pour être à l'heure. Si elle est trop lente (moins de 90 %), il monte d'un niveau.

Il ne redescend pas avant la fin de la chauffe : une chauffe courte à forte puissance vaut mieux qu'une longue.
Les exceptions : Confort et Boost redescendent une fois la cible atteinte, le [préchauffage](Prechauffage) revient à la
puissance préférée quand la cible du jour est atteinte avant l'heure, et Auto fait de même le jour.

**Auto, le jour** (depuis la 2.16.1) : dès que la pièce atteint la cible du jour, souvent juste après un
préchauffage, NovaLink revient **tout de suite** à la *puissance préférée*, sans attendre le délai entre deux
changements. Tant que la pièce est à la cible ou au-dessus, il ne remonte plus la puissance. La fin de la montée,
jusqu'au seuil d'arrêt, se fait doucement.

Limites toujours respectées : *puissance maximale*, nuit silencieuse, et pas de hausse à moins de 2 °C de la
température maximale.

## Ce que NovaLink apprend tout seul

### Les pertes de la maison

Quand le poêle est éteint depuis une heure, NovaLink mesure à quelle vitesse la pièce refroidit, et la compare à
l'écart avec l'extérieur. Il en déduit un coefficient de pertes (°C/h perdus par °C d'écart). Il faut une
*température extérieure*.

### Ce que chaque puissance apporte

Après 15 min de travail à une même puissance, NovaLink mesure la montée de la pièce sur au moins 40 min. Il ajoute
les pertes de ce moment-là : la mesure vaut alors quel que soit le temps dehors. Un jour froid démarre donc
naturellement à une puissance plus haute.

- Il faut **3 mesures** d'un niveau avant de s'en servir.
- Seules les **12 dernières** comptent, par leur **médiane** : une mesure bizarre (une porte ouverte, le soleil) ne
  change rien.
- Mesures seulement en Éco, Auto et Absence (en Confort, Boost et Manuel le poêle module de lui-même). Aucune
  pendant un feu faible ou une fenêtre ouverte.
- Sans température extérieure, NovaLink apprend la montée brute de chaque niveau.

L'attribut `power_rates` du thermostat montre la montée attendue de chaque niveau mesuré (°C/h).

### Les fumées habituelles

Avec une *température des fumées*, NovaLink apprend l'écart habituel fumées − pièce à chaque puissance, après
30 min de travail stable. Si les fumées tombent nettement en dessous (85 % de l'écart habituel) pendant 20 min, le
feu faiblit, souvent faute de granulés ou à cause d'un brasero sale : alerte, pas de hausse de puissance, et rien
n'est appris pendant ce temps.

Cette surveillance est coupée quand le poêle module de lui-même (sans TERM : Confort, Boost, Manuel, ou sa sonde
au-dessus de sa consigne ; avec TERM : contact ouvert) : des fumées plus froides y sont normales.

### La vitesse de chauffe globale

Le capteur *Vitesse de chauffe* donne la montée moyenne de cycles entiers, allumage compris. Elle sert tant qu'aucun
niveau n'a été mesuré.

## Sans puissance adaptative

La puissance reste celle choisie au poêle. La nuit silencieuse la plafonne la nuit et la rend le matin.
