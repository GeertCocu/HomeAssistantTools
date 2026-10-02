"""Config flow for Lighting Curve Controller."""

from __future__ import annotations

from datetime import time

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_DAY_BRIGHTNESS,
    CONF_DIM_END_TIME,
    CONF_LATE_BRIGHTNESS,
    CONF_LATE_KELVIN,
    CONF_LIGHTS,
    CONF_SUNRISE_KELVIN,
    CONF_SUNRISE_FADE_MINUTES,
    CONF_SUNSET_BRIGHTNESS,
    CONF_SUNSET_KELVIN,
    CONF_SUNSET_FADE_MINUTES,
    CONF_WAKE_MINUTES,
    DEFAULTS,
    DOMAIN,
)


def _already_managed(hass, selected: list[str], exclude_entry_id: str | None = None) -> bool:
    selected_set = set(selected)
    return any(
        entry.entry_id != exclude_entry_id
        and selected_set.intersection({**entry.data, **entry.options}.get(CONF_LIGHTS, []))
        for entry in hass.config_entries.async_entries(DOMAIN)
    )


def _dim_end_is_valid(value) -> bool:
    try:
        selected_time = value if isinstance(value, time) else time.fromisoformat(str(value))
    except ValueError:
        return False
    return selected_time > time(22, 0)


def _schema(defaults: dict) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required("name", default=defaults.get("name", "Lighting curve")): str,
            vol.Required(CONF_LIGHTS, default=defaults.get(CONF_LIGHTS, [])): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="light", multiple=True)
            ),
            **{
                vol.Required(key, default=defaults.get(key, DEFAULTS[key])): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=low, max=high, step=step, mode=selector.NumberSelectorMode.BOX)
                )
                for key, low, high, step in (
                    (CONF_DAY_BRIGHTNESS, 0, 100, 1),
                    (CONF_SUNSET_BRIGHTNESS, 0, 100, 1),
                    (CONF_LATE_BRIGHTNESS, 0, 100, 1),
                    (CONF_SUNRISE_KELVIN, 2000, 6500, 50),
                    (CONF_SUNSET_KELVIN, 2000, 6500, 50),
                    (CONF_LATE_KELVIN, 2000, 6500, 50),
                    (CONF_WAKE_MINUTES, 1, 120, 1),
                    (CONF_SUNSET_FADE_MINUTES, 15, 120, 5),
                    (CONF_SUNRISE_FADE_MINUTES, 15, 120, 5),
                )
            },
            vol.Required(CONF_DIM_END_TIME, default=defaults.get(CONF_DIM_END_TIME, DEFAULTS[CONF_DIM_END_TIME])): selector.TimeSelector(),
        }
    )


class LightingCurveConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a shared curve group."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            if not user_input[CONF_LIGHTS]:
                return self.async_show_form(step_id="user", data_schema=_schema(user_input), errors={"base": "select_lights"})
            if not _dim_end_is_valid(user_input[CONF_DIM_END_TIME]):
                return self.async_show_form(step_id="user", data_schema=_schema(user_input), errors={CONF_DIM_END_TIME: "dim_end_after_22"})
            if _already_managed(self.hass, user_input[CONF_LIGHTS]):
                return self.async_show_form(step_id="user", data_schema=_schema(user_input), errors={"base": "lights_already_managed"})
            user_input["name"] = user_input["name"].strip()
            await self.async_set_unique_id(user_input["name"].casefold())
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=user_input["name"], data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema({}))

    @staticmethod
    def async_get_options_flow(config_entry):
        return LightingCurveOptionsFlow(config_entry)


class LightingCurveOptionsFlow(config_entries.OptionsFlow):
    """Edit the light selection and curve settings."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        current = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            if not user_input[CONF_LIGHTS]:
                return self.async_show_form(step_id="init", data_schema=_schema(user_input), errors={"base": "select_lights"})
            if not _dim_end_is_valid(user_input[CONF_DIM_END_TIME]):
                return self.async_show_form(step_id="init", data_schema=_schema(user_input), errors={CONF_DIM_END_TIME: "dim_end_after_22"})
            if _already_managed(self.hass, user_input[CONF_LIGHTS], self.config_entry.entry_id):
                return self.async_show_form(step_id="init", data_schema=_schema(user_input), errors={"base": "lights_already_managed"})
            return self.async_create_entry(data=user_input)
        return self.async_show_form(step_id="init", data_schema=_schema(current))
