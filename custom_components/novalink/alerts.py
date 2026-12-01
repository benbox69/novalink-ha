"""Alert messages, in the language of Home Assistant (English by default)."""

from __future__ import annotations

from typing import Any

MESSAGES: dict[str, dict[str, tuple[str, str]]] = {
    "en": {
        "alarm": ("Pellet stove: alarm", "The stove reports an alarm (code {code}). Check it."),
        "alarm_no_ignition": (
            "Pellet stove: ignition failed",
            "The fire did not start ({display}): hopper empty, pellets no longer coming down, brazier dirty or igniter. Empty the brazier, fill the hopper, then acknowledge the alarm on the stove.",
        ),
        "alarm_no_pellets": (
            "Pellet stove: no more pellets",
            "The fire went out for lack of pellets ({display}). Fill the hopper, empty the brazier, then acknowledge the alarm on the stove.",
        ),
        "alarm_smoke_probe": (
            "Pellet stove: smoke probe",
            "The stove reports a fault of its smoke probe ({display}). Check the probe and its connector, then acknowledge the alarm on the stove.",
        ),
        "alarm_display": ("Pellet stove: alarm", "The stove reports an alarm (code {code}): {display}. Check it."),
        "alarm_weak_fire": (
            "Pellet stove: alarm",
            "The stove reports an alarm (code {code}). The fire had been weak since {since}: probably no more pellets, or they no longer come down. Check the hopper, the screw and the brazier.",
        ),
        "ignition_failed": (
            "Pellet stove: ignition failed",
            "The stove did not reach the working state. Check the igniter, the pellets and the brazier.",
        ),
        "ignition_blocked": (
            "Pellet stove: ignition stopped",
            "{count} failed ignitions in a row: NovaLink does not try again. Check and empty the brazier, then choose a preset to resume.",
        ),
        "no_temperature": (
            "Pellet stove: no temperature",
            "No room temperature for {minutes} min while the stove burns: NovaLink cannot stop it on its threshold.",
        ),
        "too_hot": (
            "Pellet stove: safety limit",
            "{temperature} °C: the stove is stopped, and stays off until the room cools down.",
        ),
        "silent_sensor": (
            "Pellet stove: room sensor lost",
            "The room sensor no longer reports: NovaLink regulates on the stove probe meanwhile.",
        ),
        "frozen_sensor": (
            "Pellet stove: frozen sensor?",
            "The room temperature has stayed at {temperature} °C for {hours} h while the stove works. Check the sensor.",
        ),
        "unknown_state": ("Pellet stove: unknown state", "The stove reports “{state}”, which NovaLink does not know."),
        "unreachable": ("Pellet stove: no connection", "The stove has not answered for {minutes} min."),
        "reachable": ("Pellet stove: connected again", "The stove answers again."),
        "weak_fire": (
            "Pellet stove: weak fire",
            "Smoke at {smoke} °C, usually {usual} °C at power {level}. Check the pellets and the brazier.",
        ),
        "low_level": ("Pellet stove: refill soon", "Hopper at {percent} % (about {kg} kg of pellets)."),
        "night_pellets": (
            "Pellet stove: not enough pellets for the night",
            "About {kg} kg of pellets left, about {need} kg needed until the morning pre-heat ends. Fill the hopper before going to bed.",
        ),
        "cleaning_due": ("Pellet stove: cleaning due", "{hours} h of burning since the last cleaning."),
        "service_due": ("Pellet stove: service due", "{hours} h of burning since the last service."),
        "eeprom_budget": (
            "Pellet stove: EEPROM budget reached",
            "{count} writes today: no more setpoint or power change until midnight.",
        ),
    },
    "fr": {
        "alarm": ("Poêle : alarme", "Le poêle signale une alarme (code {code}). À vérifier."),
        "alarm_no_ignition": (
            "Poêle : échec d'allumage",
            "Le feu n'a pas pris ({display}) : trémie vide, granulés qui ne descendent plus, brasero encrassé ou bougie. Vide le brasero, remplis la trémie, puis acquitte l'alarme sur le poêle.",
        ),
        "alarm_no_pellets": (
            "Poêle : plus de granulés",
            "Le feu s'est éteint faute de granulés ({display}). Remplis la trémie, vide le brasero, puis acquitte l'alarme sur le poêle.",
        ),
        "alarm_smoke_probe": (
            "Poêle : sonde des fumées",
            "Le poêle signale un défaut de sa sonde des fumées ({display}). Vérifie la sonde et son connecteur, puis acquitte l'alarme sur le poêle.",
        ),
        "alarm_display": ("Poêle : alarme", "Le poêle signale une alarme (code {code}) : {display}. À vérifier."),
        "alarm_weak_fire": (
            "Poêle : alarme",
            "Le poêle signale une alarme (code {code}). Le feu faiblissait depuis {since} : probablement plus de granulés, ou ils ne descendent plus. Vérifie la trémie, la vis et le brasero.",
        ),
        "ignition_failed": (
            "Poêle : échec d'allumage",
            "Le poêle n'a pas atteint l'état « travail ». Vérifie la bougie, les granulés et le brasero.",
        ),
        "ignition_blocked": (
            "Poêle : allumage suspendu",
            "{count} échecs d'allumage de suite : NovaLink n'essaie plus. Vérifie et vide le brasero, puis choisis un mode pour reprendre.",
        ),
        "no_temperature": (
            "Poêle : plus de température",
            "Pas de température ambiante depuis {minutes} min alors que le poêle chauffe : NovaLink ne peut pas l'arrêter sur son seuil.",
        ),
        "too_hot": (
            "Poêle : température maximale",
            "{temperature} °C : le poêle est arrêté, et le reste tant que la pièce n'a pas refroidi.",
        ),
        "silent_sensor": (
            "Poêle : sonde de la pièce perdue",
            "La sonde de la pièce ne répond plus : NovaLink régule sur la sonde du poêle en attendant.",
        ),
        "frozen_sensor": (
            "Poêle : sonde figée ?",
            "La température ambiante reste à {temperature} °C depuis {hours} h alors que le poêle travaille. Vérifie la sonde.",
        ),
        "unknown_state": ("Poêle : état inconnu", "Le poêle annonce « {state} », que NovaLink ne connaît pas."),
        "unreachable": ("Poêle : plus de connexion", "Le poêle ne répond plus depuis {minutes} min."),
        "reachable": ("Poêle : de nouveau connecté", "Le poêle répond de nouveau."),
        "weak_fire": (
            "Poêle : feu faible",
            "Fumées à {smoke} °C, d'habitude {usual} °C en puissance {level}. Vérifie les granulés et le brasero.",
        ),
        "low_level": ("Poêle : recharge à prévoir", "Réservoir à {percent} % (environ {kg} kg de granulés)."),
        "night_pellets": (
            "Poêle : pas assez de granulés pour la nuit",
            "Il reste environ {kg} kg de granulés, il en faut environ {need} kg jusqu'à la fin de la préchauffe du matin. Remplis le réservoir avant d'aller te coucher.",
        ),
        "cleaning_due": ("Poêle : nettoyage à faire", "{hours} h de combustion depuis le dernier nettoyage."),
        "service_due": ("Poêle : révision à faire", "{hours} h de combustion depuis la dernière révision."),
        "eeprom_budget": (
            "Poêle : budget EEPROM atteint",
            "{count} écritures aujourd'hui : plus de changement de consigne ni de puissance avant minuit.",
        ),
    },
}


ACTIONS: dict[str, dict[str, str]] = {
    "en": {"acknowledge": "Acknowledge"},
    "fr": {"acknowledge": "Acquitter"},
}


def action_title(language: str, key: str) -> str:
    """Title of a notification button."""
    return ACTIONS.get((language or "en").split("-")[0], ACTIONS["en"])[key]


def message(language: str, key: str, **values: Any) -> tuple[str, str]:
    """(title, text) of an alert."""
    table = MESSAGES.get((language or "en").split("-")[0], MESSAGES["en"])
    title, text = table[key]
    if not values.get("display"):
        text = text.replace(" ({display})", "")  # the board does not publish the display
    return title, text.format(**values)
