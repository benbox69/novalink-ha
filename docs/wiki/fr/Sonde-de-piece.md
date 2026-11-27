# Sonde de pièce

La sonde d'un poêle est dans le poêle ou juste à côté : elle suit le poêle plus que la pièce. Un thermomètre posé
dans la pièce, loin du poêle, donne la vraie température de vie.

## Réglage

- *Sonde d'ambiance* : le thermomètre de la pièce.
- *Sonde du poêle* : la sonde du poêle (`Température ambiante` sur la carte NovaLink).

Éco, Auto et Absence régulent alors sur la pièce. Confort, Boost et Manuel régulent toujours sur la sonde du poêle,
sauf avec le [contact TERM](Contact-TERM).

## Ce que NovaLink fait avec deux sondes

- **Consigne du poêle plus haute** (Éco, Auto, Absence), pour que le poêle ne module pas tout seul sur sa propre
  sonde. Elle doit rester au-dessus du *seuil d'arrêt + 1 °C + marge de la sonde du poêle* (5 °C par défaut).
  NovaLink ne l'écrit que si elle est trop basse ; il met alors la valeur qui convient à toutes les cibles de ces
  modes. Cela ne vaut pas avec le contact TERM (consigne basse). En Confort, Boost et Manuel sans TERM, la consigne
  est la cible, sans marge.
- **Température maximale** : la plus chaude des deux sondes compte.
- **Sonde perdue** : si le thermomètre ne répond plus (indisponible), sa dernière valeur tient **10 minutes**. Ensuite,
  la sonde du poêle le remplace. Une coupure courte ne déclenche donc rien.
- **Sonde muette** : sans aucune mesure pendant la durée *Sonde de pièce muette* (240 min par défaut), même chose.
- **Retour de la sonde** : NovaLink revient aussitôt sur le thermomètre. Une chauffe lancée sur la sonde du poêle
  s'arrête à la cible (et pas au seuil d'arrêt) dès que la pièce y est.
- **Saut brusque** : un changement de plus de 2 °C d'un coup attend 30 min avant d'être cru.
- **Au démarrage de Home Assistant** : NovaLink attend jusqu'à 10 min le thermomètre avant de décider quoi que ce
  soit, pour ne pas allumer sur la sonde du poêle par erreur.

## Changer de thermomètre

Remplacer un thermomètre de pièce par un autre **garde l'apprentissage** : ce qui a été mesuré reste, et sera
affiné. Passer de la sonde du poêle à un thermomètre de pièce (ou l'inverse) repart de zéro, car les vitesses
n'ont rien à voir.

## Bien régler un thermomètre Zigbee

Beaucoup de thermomètres n'envoient une mesure que quand la température bouge de 1 °C, ou une fois par heure.
C'est trop peu pour NovaLink.

Avec Zigbee2MQTT, régler le *reporting* de la température :

| | Valeur conseillée |
|---|---|
| Changement minimal | 10 (soit 0,1 °C) |
| Intervalle minimal | 60 s |
| Intervalle maximal | 1800 s |

Un thermomètre sur pile dort : le réglage doit être envoyé juste après un de ses messages (le réveiller en le
chauffant un peu dans la main, par exemple).

## Conseils

- Placer le thermomètre loin du poêle, d'une fenêtre et du soleil.
- Une pièce chauffe lentement : garder un *délai entre deux changements* d'au moins 30 min.
