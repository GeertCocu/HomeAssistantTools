# BILRESA bedroom light controls

`bilresa_bedroom_lights.yaml` is a reusable Home Assistant automation
blueprint for IKEA BILRESA dual-button remotes paired through Matter.

## Button behavior

| Gesture | Button 1 light target | Button 2 light target |
| --- | --- | --- |
| Single press | Toggle | Toggle |
| Double press | Dim by configured step | Dim by configured step |
| Long press | Brighten by configured step | Brighten by configured step |

Each brightness gesture applies one step. The default step is 20 percentage
points, with a 0.3 second transition. Expand **Advanced settings** to change
the step or transition. By default, dimming below 1% turns the light off; enable
**Keep light on at minimum brightness** to clamp it at 1% instead.

## Set up

1. Pair each remote with Home Assistant's Matter integration. BILRESA uses
   Matter over Thread, so the Home Assistant Matter setup needs a Thread border
   router.
2. Optionally, in **Settings → Devices & services → Helpers**, create **Light
   groups** for any collections of lamps you want to control together.
3. Import the blueprint from this repository's `blueprints/automation` folder
   (or copy the YAML into Home Assistant's `blueprints/automation` directory).
4. Create an automation from the blueprint for each remote. Select the remote
   and a light or light group for each button. The automation watches the device
   and routes Button 1 to its selected target and Button 2 to its selected target.

The blueprint identifies the physical buttons from the event entity name or ID,
which Home Assistant normally labels with “Button 1” and “Button 2”. If the
event names differ from the common Matter names `multi_press_1`, `multi_press_2`,
and `long_press`, inspect the event entity in Developer Tools and adjust those
three values in the blueprint.
