"""Action buttons for Lighting Curve Controller."""

from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        [
            CurveActionButton(entry.runtime_data.coordinator, entry, "apply", "Apply current curve"),
            CurveActionButton(entry.runtime_data.coordinator, entry, "wake", "Start wake ramp"),
        ]
    )


class CurveActionButton(CoordinatorEntity, ButtonEntity):
    """Expose a one-shot action to dashboards and automations."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, entry, action, name):
        super().__init__(coordinator)
        self._coordinator = coordinator
        self._action = action
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{action}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "HomeAssistantTools",
            "model": "Lighting curve controller",
        }

    async def async_press(self):
        if self._action == "wake":
            await self._coordinator.async_wake()
        else:
            await self._coordinator.async_apply()
