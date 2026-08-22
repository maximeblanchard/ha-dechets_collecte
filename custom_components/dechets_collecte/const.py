"""Constantes pour l'intégration Collecte des déchets."""

DOMAIN = "dechets_collecte"

CONF_NAME = "name"
CONF_SCHEDULE = "schedule"
CONF_NOTIFY_TARGET = "notify_target"
CONF_HOUR = "hour"

DEFAULT_HOUR = "18:00:00"

PLATFORMS = ["binary_sensor", "sensor"]

SERVICE_VERIFIER = "verifier"

# Mêmes clés que dans les fichiers poubelle.json / carton.json d'origine
MONTHS_FR = [
    "janvier",
    "fevrier",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "aout",
    "septembre",
    "octobre",
    "novembre",
    "decembre",
]
