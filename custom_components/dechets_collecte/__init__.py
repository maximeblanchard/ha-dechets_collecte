"""Intégration Collecte des déchets.

Remplace le trio Jenkins (cron 18h) + script Node + event Home Assistant
par une vérification native, planifiée directement dans Home Assistant,
avec envoi de notification intégré (plus besoin d'automatisation à côté).
"""
from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from typing import Any, Awaitable, Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_change

from .const import (
    CONF_HOUR,
    CONF_NAME,
    CONF_NOTIFY_TARGET,
    CONF_SCHEDULE,
    DEFAULT_HOUR,
    DOMAIN,
    MONTHS_FR,
    PLATFORMS,
    SERVICE_VERIFIER,
)

_LOGGER = logging.getLogger(__name__)

CHECKS_KEY = f"{DOMAIN}_checks"


def get_conf(entry: ConfigEntry, key: str, default: Any = None) -> Any:
    """Options (modifiées via le bouton Configurer) prioritaires sur data (création initiale)."""
    if key in entry.options:
        return entry.options[key]
    return entry.data.get(key, default)


class DechetsRuntimeData:
    """État calculé, partagé entre la boucle de vérification et les entités."""

    def __init__(self, name: str, schedule: dict[str, list[int]]) -> None:
        self.name = name
        self.schedule = schedule
        self.collecte_demain: bool = False
        self.prochaine_collecte: date | None = None

    def refresh(self, today: date) -> None:
        tomorrow = today + timedelta(days=1)
        self.collecte_demain = tomorrow.day in self.schedule.get(
            MONTHS_FR[tomorrow.month - 1], []
        )
        self.prochaine_collecte = self._next_date(today)

    def _next_date(self, today: date) -> date | None:
        for offset in range(366):
            d = today + timedelta(days=offset)
            if d.day in self.schedule.get(MONTHS_FR[d.month - 1], []):
                return d
        return None


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Setup global : enregistre le service manuel de vérification."""
    hass.data.setdefault(DOMAIN, {})
    hass.data.setdefault(CHECKS_KEY, {})

    async def _handle_service(call: ServiceCall) -> None:
        for check_fn in list(hass.data.get(CHECKS_KEY, {}).values()):
            await check_fn()

    if not hass.services.has_service(DOMAIN, SERVICE_VERIFIER):
        hass.services.async_register(DOMAIN, SERVICE_VERIFIER, _handle_service)

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    schedule = json.loads(get_conf(entry, CONF_SCHEDULE, "{}"))
    runtime = DechetsRuntimeData(get_conf(entry, CONF_NAME, entry.title), schedule)
    runtime.refresh(date.today())

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = runtime

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _check_tomorrow(_now=None) -> None:
        """Rejoue exactement la logique du script Node : vérifie demain et notifie."""
        runtime.refresh(date.today())
        async_dispatcher_send(hass, f"{DOMAIN}_{entry.entry_id}_update")

        if runtime.collecte_demain:
            target = get_conf(entry, CONF_NOTIFY_TARGET)
            if target:
                service = target.split(".", 1)[-1]
                try:
                    await hass.services.async_call(
                        "notify",
                        service,
                        {
                            "title": "Collecte des déchets",
                            "message": f"🗑️ Demain : collecte « {runtime.name} »",
                        },
                        blocking=False,
                    )
                except Exception:  # noqa: BLE001
                    _LOGGER.exception(
                        "Impossible d'envoyer la notification via notify.%s", service
                    )

            # Conservé pour compatibilité avec d'anciennes automatisations
            # basées sur l'event du script Node.
            hass.bus.async_fire(
                f"{DOMAIN}_collecte",
                {
                    "type": runtime.name,
                    "date": str(date.today() + timedelta(days=1)),
                },
            )

    async def _midnight_refresh(_now=None) -> None:
        runtime.refresh(date.today())
        async_dispatcher_send(hass, f"{DOMAIN}_{entry.entry_id}_update")

    hour_str = get_conf(entry, CONF_HOUR, DEFAULT_HOUR)
    hour, minute = (int(part) for part in hour_str.split(":")[:2])

    entry.async_on_unload(
        async_track_time_change(hass, _check_tomorrow, hour=hour, minute=minute, second=0)
    )
    entry.async_on_unload(
        async_track_time_change(hass, _midnight_refresh, hour=0, minute=1, second=0)
    )
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))

    hass.data[CHECKS_KEY][entry.entry_id] = _check_tomorrow

    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        hass.data.get(CHECKS_KEY, {}).pop(entry.entry_id, None)
    return unloaded
