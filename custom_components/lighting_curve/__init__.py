"""Lighting Curve Controller integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Context, Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    CONF_LIGHTS,
    DEFAULTS,
    DOMAIN,
    PLATFORMS,
    SERVICE_APPLY,
    SERVICE_DISABLE_SYNC,
    SERVICE_ENABLE_SYNC,
    SERVICE_WAKE,
)

_LOGGER = logging.getLogger(__name__)
LightingCurveEntry = ConfigEntry


@dataclass
class LightingCurveRuntime:
    """Runtime data associated with a configured curve group."""

    coordinator: "LightingCurveCoordinator"


class LightingCurveCoordinator(DataUpdateCoordinator[dict]):
    """Shared curve state and control for one selected light group."""

    def __init__(self, hass: HomeAssistant, entry: LightingCurveEntry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN)
        self.entry = entry
        self.options = {**entry.data, **entry.options}
        self.lights: list[str] = list(self.options[CONF_LIGHTS])
        self.sync_enabled = False
        self.disabled_lights: set[str] = set()
        self.wake_active = False
        self.expected_contexts: set[str] = set()
        self.wake_task = None
        self._unsub_state = None
        self._unsub_clock = None
        self._last_sunrise: datetime | None = None
        self._last_sunset: datetime | None = None
        self._store = Store(hass, 1, f"lighting_curve_{entry.entry_id}_sun_events")

    def calculate_targets(self, now: datetime | None = None) -> tuple[int, int]:
        """Return brightness and color-temperature targets."""
        now = now or datetime.now().astimezone()
        sun = self.hass.states.get("sun.sun")
        above_horizon = sun is not None and sun.state == "above_horizon"
        day = float(self.options.get("day_brightness", DEFAULTS["day_brightness"]))
        peak = float(self.options.get("sunset_brightness", DEFAULTS["sunset_brightness"]))
        late = float(self.options.get("late_brightness", DEFAULTS["late_brightness"]))
        sunrise_kelvin = float(self.options.get("sunrise_kelvin", DEFAULTS["sunrise_kelvin"]))
        sunset_kelvin = float(self.options.get("sunset_kelvin", DEFAULTS["sunset_kelvin"]))
        late_kelvin = float(self.options.get("late_kelvin", DEFAULTS["late_kelvin"]))
        sunrise_fade_minutes = int(self.options.get("sunrise_fade_minutes", DEFAULTS["sunrise_fade_minutes"]))
        next_rising = sun.attributes.get("next_rising") if sun else None
        if isinstance(next_rising, str):
            try:
                next_rising = datetime.fromisoformat(next_rising)
            except ValueError:
                next_rising = None
        today_sunset = self._last_sunset is not None and self._last_sunset.date() == now.date()
        dim_start = now.replace(hour=22, minute=0, second=0, microsecond=0)
        dim_end_value = self.options.get("dim_end_time", DEFAULTS["dim_end_time"])
        dim_end_clock = time.fromisoformat(str(dim_end_value))
        dim_end = now.replace(
            hour=dim_end_clock.hour,
            minute=dim_end_clock.minute,
            second=dim_end_clock.second,
            microsecond=0,
        )
        if dim_end <= dim_start:
            dim_end = dim_start + timedelta(minutes=1)

        if above_horizon:
            brightness = day
            next_setting = sun.attributes.get("next_setting") if sun else None
            start = self._last_sunrise
            if start and next_setting and next_setting > start:
                fraction = self._smooth((now - start).total_seconds() / (next_setting - start).total_seconds())
                kelvin = sunrise_kelvin + (sunset_kelvin - sunrise_kelvin) * fraction
            else:
                kelvin = sunrise_kelvin
        elif next_rising is not None and now >= next_rising - timedelta(minutes=sunrise_fade_minutes):
            fraction = (now - (next_rising - timedelta(minutes=sunrise_fade_minutes))).total_seconds() / (
                sunrise_fade_minutes * 60
            )
            eased = self._smooth(fraction)
            brightness = late * (1 - eased)
            kelvin = late_kelvin + (sunrise_kelvin - late_kelvin) * eased
        elif today_sunset and now >= dim_end:
            brightness, kelvin = late, late_kelvin
        elif today_sunset and now >= dim_start:
            fraction = (now - dim_start).total_seconds() / (dim_end - dim_start).total_seconds()
            eased = self._smooth(fraction)
            brightness = peak + (late - peak) * eased
            kelvin = sunset_kelvin + (late_kelvin - sunset_kelvin) * eased
        elif today_sunset and now >= self._last_sunset:
            fade_minutes = int(self.options.get("sunset_fade_minutes", DEFAULTS["sunset_fade_minutes"]))
            fade_end = min(self._last_sunset + timedelta(minutes=fade_minutes), dim_start)
            if now < fade_end:
                fraction = (now - self._last_sunset).total_seconds() / (fade_end - self._last_sunset).total_seconds()
                brightness = peak * self._smooth(fraction)
            else:
                brightness = peak
            kelvin = sunset_kelvin
        elif not today_sunset:
            brightness, kelvin = late, late_kelvin
        else:
            brightness, kelvin = day, sunrise_kelvin

        return round(min(100, max(0, brightness)), 1), round(min(6500, max(2000, kelvin)))

    @staticmethod
    def _smooth(fraction: float) -> float:
        """Cubic smoothstep for gentle starts and ends to each ramp."""
        x = min(1.0, max(0.0, fraction))
        return x * x * (3 - 2 * x)

    async def async_setup(self) -> None:
        """Start listeners, restore event timestamps and publish current targets."""
        saved = await self._store.async_load() or {}
        self._last_sunrise = datetime.fromisoformat(saved["sunrise"]) if saved.get("sunrise") else None
        self._last_sunset = datetime.fromisoformat(saved["sunset"]) if saved.get("sunset") else None
        self.sync_enabled = bool(saved.get("sync_enabled", False))
        self.disabled_lights = set(saved.get("disabled_lights", [])) & set(self.lights)

        @callback
        def state_changed(event: Event) -> None:
            entity_id = event.data.get("entity_id")
            new_state = event.data.get("new_state")
            old_state = event.data.get("old_state")
            if entity_id == "sun.sun" and new_state is not None:
                if old_state is not None and old_state.state == "below_horizon" and new_state.state == "above_horizon":
                    self._last_sunrise = datetime.now().astimezone()
                    self.hass.async_create_task(self._async_save_sun_events())
                elif old_state is not None and old_state.state == "above_horizon" and new_state.state == "below_horizon":
                    self._last_sunset = datetime.now().astimezone()
                    self.hass.async_create_task(self._async_save_sun_events())
                self.hass.async_create_task(self.async_refresh_and_apply())
                return
            if entity_id not in self.lights or new_state is None or old_state is None or old_state == new_state:
                return
            if old_state.state in ("unknown", "unavailable") or new_state.state in ("unknown", "unavailable"):
                return
            watched = {
                "brightness",
                "color_mode",
                "color_temp",
                "color_temp_kelvin",
                "hs_color",
                "rgb_color",
                "state",
                "xy_color",
            }
            if old_state.state == new_state.state and all(
                old_state.attributes.get(key) == new_state.attributes.get(key) for key in watched - {"state"}
            ):
                return
            if new_state.context.id in self.expected_contexts:
                self.expected_contexts.discard(new_state.context.id)
                return
            if self.sync_enabled and entity_id not in self.disabled_lights:
                self.hass.async_create_task(self.async_disable_light(entity_id))

        self._unsub_state = self.hass.bus.async_listen(EVENT_STATE_CHANGED, state_changed)
        self._unsub_clock = async_track_time_change(self.hass, self._minute_tick, second=0)
        self.entry.async_on_unload(self.entry.add_update_listener(self._async_options_updated))
        await self.async_refresh_and_apply()

    async def _async_save_sun_events(self) -> None:
        await self._store.async_save(
            {
                "sunrise": self._last_sunrise.isoformat() if self._last_sunrise else None,
                "sunset": self._last_sunset.isoformat() if self._last_sunset else None,
                "sync_enabled": self.sync_enabled,
                "disabled_lights": sorted(self.disabled_lights),
            }
        )

    async def async_unload(self) -> None:
        if self._unsub_state:
            self._unsub_state()
        if self._unsub_clock:
            self._unsub_clock()
        if self.wake_task:
            self.wake_task.cancel()

    async def _async_options_updated(self, hass: HomeAssistant, entry: LightingCurveEntry) -> None:
        await hass.config_entries.async_reload(entry.entry_id)

    async def _minute_tick(self, now: datetime) -> None:
        await self.async_refresh_and_apply()

    async def async_refresh_and_apply(self) -> None:
        brightness, kelvin = self.calculate_targets()
        self.async_set_updated_data({
            "brightness": brightness,
            "color_temp_kelvin": kelvin,
            "sync_enabled": self.sync_enabled,
            "wake_active": self.wake_active,
            "disabled_lights": sorted(self.disabled_lights),
        })
        if self.sync_enabled and not self.wake_active:
            await self.async_apply(force=False)

    async def async_apply(self, force: bool = True, entity_ids: list[str] | None = None) -> None:
        brightness, kelvin = self.calculate_targets()
        for entity_id in entity_ids or self.lights:
            if not force and (not self.sync_enabled or entity_id in self.disabled_lights):
                continue
            state = self.hass.states.get(entity_id)
            if state is None or state.state in ("unknown", "unavailable"):
                continue
            if not force:
                if brightness <= 0 and state.state == "off":
                    continue
                if brightness > 0 and state.state == "on":
                    actual_brightness = float(state.attributes.get("brightness", 0)) / 255 * 100
                    color_modes = state.attributes.get("supported_color_modes", [])
                    actual_kelvin = state.attributes.get("color_temp_kelvin")
                    brightness_matches = abs(actual_brightness - brightness) < 1
                    color_matches = "color_temp" not in color_modes or actual_kelvin is None or abs(actual_kelvin - kelvin) < 25
                    if brightness_matches and color_matches:
                        continue
            context = Context()
            self.expected_contexts.add(context.id)
            self.hass.loop.call_later(60, self.expected_contexts.discard, context.id)
            if brightness <= 0:
                await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, context=context, blocking=True)
                continue
            modes = state.attributes.get("supported_color_modes", [])
            data = {"entity_id": entity_id, "brightness_pct": brightness}
            if "color_temp" in modes:
                low = state.attributes.get("min_color_temp_kelvin", 2000)
                high = state.attributes.get("max_color_temp_kelvin", 6500)
                data["color_temp_kelvin"] = min(high, max(low, kelvin))
            await self.hass.services.async_call("light", "turn_on", data, context=context, blocking=True)

    async def async_enable_sync(self) -> None:
        self.sync_enabled = True
        self.disabled_lights.clear()
        await self._async_save_sun_events()
        await self.async_apply()
        self.async_set_updated_data({**(self.data or {}), "sync_enabled": True, "disabled_lights": []})

    async def async_disable_sync(self) -> None:
        self.sync_enabled = False
        await self._async_save_sun_events()
        if self.wake_task and not self.wake_task.done():
            self.wake_task.cancel()
        self.wake_active = False
        self.async_set_updated_data({**(self.data or {}), "sync_enabled": False, "wake_active": False})

    async def async_enable_light(self, entity_id: str) -> None:
        """Resume one light, leaving its peers' override state intact."""
        if entity_id not in self.lights:
            return
        if not self.sync_enabled:
            self.sync_enabled = True
            self.disabled_lights.update(set(self.lights) - {entity_id})
        self.disabled_lights.discard(entity_id)
        await self._async_save_sun_events()
        await self.async_apply(entity_ids=[entity_id])
        self.async_set_updated_data({
            **(self.data or {}),
            "sync_enabled": True,
            "disabled_lights": sorted(self.disabled_lights),
        })

    async def async_disable_light(self, entity_id: str) -> None:
        """Pause one light without stopping the rest of its curve group."""
        self.disabled_lights.add(entity_id)
        if set(self.lights).issubset(self.disabled_lights):
            self.sync_enabled = False
        await self._async_save_sun_events()
        self.async_set_updated_data({
            **(self.data or {}),
            "sync_enabled": self.sync_enabled,
            "disabled_lights": sorted(self.disabled_lights),
        })

    async def async_wake(self) -> None:
        if self.wake_task and not self.wake_task.done():
            self.wake_task.cancel()
        self.wake_task = self.hass.async_create_task(self._async_run_wake())

    async def _async_run_wake(self) -> None:
        import asyncio

        self.wake_active = True
        brightness, kelvin = self.calculate_targets()
        target = min(75, brightness)
        duration = int(self.options.get("wake_minutes", DEFAULTS["wake_minutes"]))
        self.async_set_updated_data({**(self.data or {}), "wake_active": True})
        try:
            wake_lights = [entity_id for entity_id in self.lights if entity_id not in self.disabled_lights]
            if target > 0 and wake_lights:
                for entity_id in wake_lights:
                    state = self.hass.states.get(entity_id)
                    if state is None or state.state in ("unknown", "unavailable"):
                        continue
                    modes = state.attributes.get("supported_color_modes", [])
                    data = {"entity_id": entity_id, "brightness_pct": 1}
                    if "color_temp" in modes:
                        data["color_temp_kelvin"] = kelvin
                    context = Context()
                    self.expected_contexts.add(context.id)
                    self.hass.loop.call_later(60, self.expected_contexts.discard, context.id)
                    await self.hass.services.async_call("light", "turn_on", data, context=context, blocking=True)
                    data = {"entity_id": entity_id, "brightness_pct": target, "transition": duration * 60}
                    if "color_temp" in modes:
                        data["color_temp_kelvin"] = kelvin
                    context = Context()
                    self.expected_contexts.add(context.id)
                    self.hass.loop.call_later(60, self.expected_contexts.discard, context.id)
                    await self.hass.services.async_call("light", "turn_on", data, context=context, blocking=True)
                await asyncio.sleep(duration * 60)
            self.wake_active = False
            self.sync_enabled = any(entity_id not in self.disabled_lights for entity_id in self.lights)
            await self._async_save_sun_events()
            await self.async_apply(force=False)
        except asyncio.CancelledError:
            self.wake_active = False
            raise
        finally:
            self.async_set_updated_data({**(self.data or {}), "wake_active": self.wake_active})


async def async_setup_entry(hass: HomeAssistant, entry: LightingCurveEntry) -> bool:
    """Set up a curve group."""
    coordinator = LightingCurveCoordinator(hass, entry)
    entry.runtime_data = LightingCurveRuntime(coordinator)
    await coordinator.async_setup()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _async_register_services(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LightingCurveEntry) -> bool:
    """Unload a curve group."""
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.coordinator.async_unload()
        return True
    return False


def _async_register_services(hass: HomeAssistant) -> None:
    """Register services shared by configured curve groups."""
    if hass.services.has_service(DOMAIN, SERVICE_APPLY):
        return

    async def invoke(call, method: str) -> None:
        requested = call.data.get("config_entry_id")
        for entry in hass.config_entries.async_entries(DOMAIN):
            try:
                runtime = entry.runtime_data
            except RuntimeError:
                continue
            if runtime is not None and (requested is None or entry.entry_id == requested):
                await getattr(runtime.coordinator, method)()

    for service, method in (
        (SERVICE_APPLY, "async_apply"),
        (SERVICE_ENABLE_SYNC, "async_enable_sync"),
        (SERVICE_DISABLE_SYNC, "async_disable_sync"),
        (SERVICE_WAKE, "async_wake"),
    ):
        async def handler(call, method=method):
            await invoke(call, method)
        hass.services.async_register(DOMAIN, service, handler)
