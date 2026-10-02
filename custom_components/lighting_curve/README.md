# Lighting Curve Controller

This integration manages one curve group of lights. Install it through HACS, restart Home Assistant, then add **Lighting Curve Controller** from **Settings → Devices & services**. During setup, select as many lights as should share the curve. You can edit the selected lights and values later from the integration's Configure flow. Add another controller to manage a different group with its own curve.

## Curve defaults

- Brightness target is 0% while the sun is above the horizon; a zero target turns the lights off.
- Brightness stays at 0% during daylight. At sunset it eases smoothly from 0% to 75% over a configurable fade-up (60 minutes by default), then holds until 22:00. Dimming starts at 22:00 and eases to 10% by 23:00 by default, then holds overnight until it eases back to off during the configurable 60 minutes before sunrise.
- Positive brightness turns each selected light on at that target.
- Color temperature is an independent, eased curve: 4000 K at sunrise toward 2700 K at sunset, holding through the evening, then easing toward 2200 K during the 22:00–23:00 dim. It is sent only to lights that support color temperature, within each light's reported range.
- The controller's group synchronization switch can pause or resume the whole group. Each light also has an individual synchronization switch. A manual state, brightness, or color change pauses only that light; the other selected lights continue following the shared curve.
- Wake can be started externally. It ramps from 1% to the current brightness target capped at 75%, then resumes sync and reapplies the current targets. The ramp duration is configurable. A manual change pauses that light's ramp and synchronization; the other lights continue.

Both curves use smoothstep easing to avoid abrupt changes in ramp speed. The sunrise-to-sunset color interpolation uses the saved sunrise and Home Assistant's next sunset. The sunset fade-up duration, sunrise fade-out duration, and the time when dimming reaches its late-night target are configurable in setup; the finish time must be later than 22:00.

## Entities and automation examples

The device created for each controller includes brightness and color-temperature target sensors, one group synchronization switch, one synchronization switch per selected light, and buttons for **Apply current curve** and **Start wake ramp**. Select the generated entities in the automation editor.

Arrival: press the controller's **Apply current curve** button. At a zero target the lights remain off; after sunset they receive the current curve target.

Resume after a manual override: turn on that light's synchronization switch. To resume all lights, turn on the controller's group synchronization switch.

Wake-up: press the controller's **Start wake ramp** button, or call the integration action:

```yaml
actions:
  - action: lighting_curve.wake
```

The integration services are `lighting_curve.apply`, `lighting_curve.enable_sync`, `lighting_curve.disable_sync`, and `lighting_curve.wake`. They can optionally target one controller by its config entry ID; when omitted, they apply to every configured controller. Prefer the per-controller buttons/switches when building an automation in the UI.

## Manual change behavior

Home Assistant does not provide a universal way for an integration to distinguish every physical switch, vendor app, or external automation action. This integration treats any non-controller state change on a selected light as an override for that light. Validate this behavior with the actual lights and bridges.

## Development status

This is an initial custom integration implementation. It has not been run against a live Home Assistant instance or packaged as a published HACS release. The repository needs a GitHub remote and public release before users can add it as a HACS custom repository.
