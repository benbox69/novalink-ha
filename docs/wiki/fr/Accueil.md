# NovaLink – intégration Home Assistant

🇬🇧 [English version](Home)

NovaLink pilote un poêle à granulés **Micronova** depuis Home Assistant. C'est le compagnon de la
[carte NovaLink](https://github.com/benbox69/novalink), mais il fonctionne avec toute interface qui publie
les entités du poêle dans Home Assistant (ESPHome, par exemple).

Il remplace le thermostat interne du poêle par un vrai thermostat :

- il allume et éteint le poêle selon la température de la pièce, avec des modes (Confort, Éco, Auto, Absence,
  Boost, Manuel) ;
- il choisit la puissance tout seul, pour chauffer fort et court plutôt que faiblement et longtemps ;
- il apprend comment ta maison chauffe et refroidit, et prépare la pièce avant le réveil ;
- il protège le poêle : jamais d'arrêt pendant l'allumage, repos minimum, mémoire du poêle ménagée,
  température maximale ;
- il prévient : alarme, échec d'allumage, poêle injoignable, granulés, entretien.

## Pages

| Page | Contenu |
|---|---|
| [Installation](Installation) | Ce qu'il faut, installer, premier réglage |
| [Configuration](Configuration) | Tous les réglages, avec leur valeur par défaut |
| [Modes](Modes) | Confort, Éco, Auto, Absence, Boost, Manuel, nuit silencieuse, bouton « Arrêter ce cycle » |
| [Planning détaillé](Planning) | Des horaires différents selon les jours : aide Planning ou Scheduler |
| [Sonde de pièce](Sonde-de-piece) | Réguler sur un thermomètre de la pièce plutôt que sur la sonde du poêle |
| [Puissance adaptative](Puissance-adaptative) | Comment la puissance est choisie et ce que NovaLink apprend |
| [Préchauffage](Prechauffage) | Avoir la bonne température à l'heure du réveil |
| [Contact TERM](Contact-TERM) | Laisser NovaLink décider seul de la modulation |
| [Sécurités](Securites) | Ce que NovaLink et la carte font pour protéger le poêle |
| [Alertes, fenêtres, granulés, entretien](Alertes-fenetres-granules-entretien) | Notifications et suivi |
| [Entités et attributs](Entites-et-attributs) | Ce que NovaLink crée dans Home Assistant |
| [Carte NovaLink](Carte-NovaLink) | Ce que la carte publie et le battement NovaLink |
| [Sans carte NovaLink](Sans-carte-NovaLink) | Un montage ESPHome `micronova` : ce qui marche et ce qui manque |
| [Dépannage](Depannage) | Questions fréquentes, où regarder quand quelque chose surprend |

## En bref : comment ça marche

```
 thermomètre de la pièce ─┐
 température extérieure ──┤                   ┌─► marche / arrêt
 fumées, état du poêle ───┼──►  NovaLink  ────┼─► puissance (1 à 5)
 présence, fenêtres ──────┘   (thermostat)    ├─► consigne du poêle
                                              ├─► contact TERM (facultatif)
                                              └─► battement vers la carte
```

Le poêle garde ses propres sécurités. NovaLink ne fait que lui envoyer les ordres qu'on donnerait au panneau :
allumer, éteindre, changer la puissance ou la consigne.

## Limites actuelles

- Poêles **Micronova** seulement : NovaLink lit les codes d'état Micronova (0 éteint… 4 travail… 8–10 alarmes).
- Mis au point sur un **Extraflame / Micronova X100 EVO**. Sur d'autres cartes, la signification de certains codes
  d'alarme peut changer.
- Le contact TERM n'a pas encore été essayé sur un vrai poêle.
- Le niveau de granulés suppose un réservoir de section constante (niveau proportionnel à la distance).
- Le stock et les alertes sur les granulés demandent un capteur de niveau. Sans lui, la quantité brûlée est
  estimée d'après la puissance.
