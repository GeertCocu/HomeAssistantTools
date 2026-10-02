"""Synchronization switch for Lighting Curve Controller."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data.coordinator
    entities = [CurveSyncSwitch(coordinator, entry)]
    for light_entity_id in coordinator.lights:
        light_state = hass.states.get(light_entity_id)
        light_name = light_state.attributes.get("friendly_name", light_entity_id) if light_state else light_entity_id
        entities.append(CurveLightSyncSwitch(coordinator, entry, light_entity_id, light_name))
    async_add_entities(entities)


class CurveSyncSwitch(CoordinatorEntity, SwitchEntity):
    """Enable or pause curve synchronization for all lights in a group."""

    _attr_has_entity_name = True
    _attr_name = "Synchronization"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_sync"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "HomeAssistantTools",
            "model": "Lighting curve controller",
        }

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

    @property
    def is_on(self):
        return self._coordinator.sync_enabled

    async def async_turn_on(self, **kwargs):
        await self._coordinator.async_enable_sync()

    async def async_turn_off(self, **kwargs):
        await self._coordinator.async_disable_sync()


class CurveLightSyncSwitch(CoordinatorEntity, SwitchEntity):
    """Enable or pause curve control for one light in a shared group."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, light_entity_id, light_name):
        super().__init__(coordinator)
        self._coordinator = coordinator
        self._light_entity_id = light_entity_id
        self._attr_name = f"{light_name} synchronization"
        self._attr_unique_id = f"{entry.entry_id}_{light_entity_id}_sync"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "HomeAssistantTools",
            "model": "Lighting curve controller",
        }

    @property
    def is_on(self):
        return self._coordinator.sync_enabled and self._light_entity_id not in self._coordinator.disabled_lights

    async def async_turn_on(self, **kwargs):
        await self._coordinator.async_enable_light(self._light_entity_id)

    async def async_turn_off(self, **kwargs):
        await self._coordinator.async_disable_light(self._light_entity_id)
