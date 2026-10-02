# HomeAssistantTools

Reusable Home Assistant tools. The Lighting Curve Controller is being developed as a HACS installable custom integration.

## Lighting Curve Controller

Install through HACS as a custom repository (category **Integration**), download the integration, and restart Home Assistant. Then choose **Settings → Devices & services → Add integration → Lighting Curve Controller**. The setup flow lets you name a controller, select multiple lights for the same curve, and set the curve defaults. There is no YAML package to copy and no per-light entity replacement.

One controller is one shared curve group. Add another named controller when a different group needs different curve values. A manual change pauses only that light; the rest of the group continues syncing. Each light has its own sync switch for resuming it. The controller-level switch resumes or pauses all lights.

The integration provides target sensors, group and per-light synchronization switches, and buttons for applying the curve or starting a wake ramp. Automations can call the buttons or the integration services. See [`custom_components/lighting_curve/`](custom_components/lighting_curve/) for the integration implementation.

The [interactive curve simulator](lighting_curve/site/index.html) shows the smooth sunset fade-up, 22:00–23:00 dimming ramp, and fade-out before sunrise with virtual lights. Its settings and manual overrides are interactive.

The HACS custom repository URL is the GitHub URL for this repository once published. This checkout has no Git remote configured yet, so it is not downloadable through HACS yet.
