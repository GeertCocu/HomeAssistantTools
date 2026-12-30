# BILRESA bedroom light controls

`bilresa_bedroom_lights.yaml` is a reusable Home Assistant automation
blueprint for IKEA BILRESA dual-button remotes paired through Matter.

## Button behavior

| Gesture | Button 1 | Button 2 |
| --- | --- | --- |
| Single press | Toggle this remote's bedside lamp | Toggle the shared bedroom light group |
| Double press | Dim bedside lamp by 20% | Dim bedroom group by 20% |
| Long press | Brighten bedside lamp by 20% | Brighten bedroom group by 20% |

Each hold produces one 20% brightness step. The light is turned on by a
brightness gesture if it was off.

## Set up

1. Pair each remote with Home Assistant's Matter integration. BILRESA uses
   Matter over Thread, so the Home Assistant Matter setup needs a Thread border
   router.
2. In **Settings → Devices & services → Helpers**, create a **Light group** for
   the general bedroom lamps. Keep the two individual nightstand lamps out of
   this group if the bedside and group controls should remain independent.
3. Import the blueprint from this repository's `blueprints/automation` folder
   (or copy the YAML into Home Assistant's `blueprints/automation` directory).
4. Create an automation from the blueprint for each remote. Select the remote,
   its own bedside light, and the shared bedroom group. The automation watches
   the device and routes Button 1 to the bedside light and Button 2 to the group.

The blueprint identifies the physical buttons from the event entity name or ID,
which Home Assistant normally labels with “Button 1” and “Button 2”. If the
event names differ from the common Matter names `multi_press_1`, `multi_press_2`,
and `long_press`, inspect the event entity in Developer Tools and adjust those
three values in the blueprint.
