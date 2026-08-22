"""Config flow pour l'intégration Collecte des déchets.

Chaque type de collecte (poubelles, cartons, ...) est une entrée de
configuration distincte : on ajoute l'intégration une première fois pour
"Poubelles", puis on l'ajoute à nouveau pour "Cartons", etc.

La mise à jour du calendrier chaque année se fait via le bouton
"Configurer" (options flow) sur l'entrée existante : pas besoin de
recréer l'intégration, on colle juste le nouveau JSON.
"""
from __future__ import annotations

import json
import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
from homeassistant.util import slugify

from .const import (
    CONF_HOUR,
    CONF_NAME,
    CONF_NOTIFY_TARGET,
    CONF_SCHEDULE,
    DEFAULT_HOUR,
    DOMAIN,
    MONTHS_FR,
)

_LOGGER = logging.getLogger(__name__)


def _validate_schedule(raw: str) -> dict[str, list[int]]:
    """Parse et valide le JSON collé par l'utilisateur.

    Format attendu identique aux fichiers poubelle.json / carton.json
    d'origine : {"janvier": [2, 6, ...], "fevrier": [...], ...}
    """
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as err:
        raise vol.Invalid("invalid_json") from err

    if not isinstance(data, dict) or not data:
        raise vol.Invalid("invalid_json")

    cleaned: dict[str, list[int]] = {}
    for month, days in data.items():
        month_key = str(month).strip().lower()
        if month_key not in MONTHS_FR:
            raise vol.Invalid("invalid_month")
        if not isinstance(days, list) or not all(
            isinstance(d, int) and 1 <= d <= 31 for d in days
        ):
            raise vol.Invalid("invalid_days")
        cleaned[month_key] = days

    return cleaned


def _notify_services(hass: HomeAssistant) -> list[str]:
    """Liste les services notify.* actuellement connus de Home Assistant."""
    services = hass.services.async_services().get("notify", {})
    return sorted(f"notify.{name}" for name in services)


def _build_schema(hass: HomeAssistant, defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, "")): selector.TextSelector(),
            vol.Optional(
                CONF_NOTIFY_TARGET, default=defaults.get(CONF_NOTIFY_TARGET, "")
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_notify_services(hass),
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_HOUR, default=defaults.get(CONF_HOUR, DEFAULT_HOUR)
            ): selector.TimeSelector(),
            vol.Required(
                CONF_SCHEDULE, default=defaults.get(CONF_SCHEDULE, "")
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
        }
    )


class DechetsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Gère la création d'une entrée (= un type de collecte)."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                _validate_schedule(user_input[CONF_SCHEDULE])
            except vol.Invalid as err:
                errors[CONF_SCHEDULE] = str(err)
            else:
                await self.async_set_unique_id(slugify(user_input[CONF_NAME]))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_NAME], data=user_input
                )

        schema = _build_schema(self.hass, user_input or {})
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> "DechetsOptionsFlow":
        return DechetsOptionsFlow(config_entry)


class DechetsOptionsFlow(config_entries.OptionsFlow):
    """Permet de mettre à jour le calendrier / la cible / l'heure sans recréer l'entrée.

    C'est ici qu'on colle le nouveau JSON chaque année.
    """

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        errors: dict[str, str] = {}
        current = {**self._entry.data, **self._entry.options}

        if user_input is not None:
            try:
                _validate_schedule(user_input[CONF_SCHEDULE])
            except vol.Invalid as err:
                errors[CONF_SCHEDULE] = str(err)
            else:
                self.hass.config_entries.async_update_entry(
                    self._entry, title=user_input[CONF_NAME]
                )
                return self.async_create_entry(title="", data=user_input)

        schema = _build_schema(self.hass, current)
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
