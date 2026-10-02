"""Constants for Lighting Curve Controller."""

DOMAIN = "lighting_curve"
PLATFORMS = ["sensor", "switch", "button"]

CONF_LIGHTS = "lights"
CONF_DAY_BRIGHTNESS = "day_brightness"
CONF_SUNSET_BRIGHTNESS = "sunset_brightness"
CONF_LATE_BRIGHTNESS = "late_brightness"
CONF_SUNRISE_KELVIN = "sunrise_kelvin"
CONF_SUNSET_KELVIN = "sunset_kelvin"
CONF_LATE_KELVIN = "late_kelvin"
CONF_WAKE_MINUTES = "wake_minutes"
CONF_SUNSET_FADE_MINUTES = "sunset_fade_minutes"
CONF_SUNRISE_FADE_MINUTES = "sunrise_fade_minutes"
CONF_DIM_END_TIME = "dim_end_time"

DEFAULTS = {
    CONF_DAY_BRIGHTNESS: 0,
    CONF_SUNSET_BRIGHTNESS: 75,
    CONF_LATE_BRIGHTNESS: 10,
    CONF_SUNRISE_KELVIN: 4000,
    CONF_SUNSET_KELVIN: 2700,
    CONF_LATE_KELVIN: 2200,
    CONF_WAKE_MINUTES: 30,
    CONF_SUNSET_FADE_MINUTES: 60,
    CONF_SUNRISE_FADE_MINUTES: 60,
    CONF_DIM_END_TIME: "23:00:00",
}

SERVICE_APPLY = "apply"
SERVICE_ENABLE_SYNC = "enable_sync"
SERVICE_DISABLE_SYNC = "disable_sync"
SERVICE_WAKE = "wake"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"
