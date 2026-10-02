"""Target sensors for Lighting Curve Controller."""

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import UnitOfTemperature, PERCENTAGE
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import LightingCurveCoordinator
from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            CurveTargetSensor(coordinator, entry, "brightness", "Brightness target", PERCENTAGE, SensorStateClass.MEASUREMENT),
            CurveTargetSensor(coordinator, entry, "color_temp_kelvin", "Color temperature target", UnitOfTemperature.KELVIN, SensorStateClass.MEASUREMENT),
        ]
    )


class CurveTargetSensor(CoordinatorEntity, SensorEntity):
    """Expose the calculated target for dashboards and automations."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, key, name, unit, state_class):
        super().__init__(coordinator)
        self._key = key
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = state_class
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "HomeAssistantTools",
            "model": "Lighting curve controller",
        }

    @property
    def native_value(self):
        return self.coordinator.data.get(self._key) if self.coordinator.data else None
