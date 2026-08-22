"""Binary sensor : vrai si la collecte a lieu demain."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([CollecteDemainBinarySensor(entry, runtime)])


class CollecteDemainBinarySensor(BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "collecte_demain"
    _attr_icon = "mdi:trash-can-outline"

    def __init__(self, entry: ConfigEntry, runtime) -> None:
        self._entry = entry
        self._runtime = runtime
        self._attr_unique_id = f"{entry.entry_id}_collecte_demain"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": runtime.name,
            "manufacturer": "Collecte des déchets (local)",
        }

    @property
    def is_on(self) -> bool:
        return self._runtime.collecte_demain

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                f"{DOMAIN}_{self._entry.entry_id}_update",
                self._handle_update,
            )
        )

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()
