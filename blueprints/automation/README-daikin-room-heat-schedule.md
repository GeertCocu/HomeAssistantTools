# Scheduled room heating for a climate entity

`daikin_room_heat_schedule.yaml` is an automation blueprint for heating a room
through a climate entity such as a Daikin AC. It reads a separate room
temperature sensor and applies external hysteresis around a time-based target.

## Behavior

- While the selected person or device tracker is `home`, the active target is
  read from the selected Schedule helper's active block. Each block needs a
  `target_temperature` value in its Additional data. If the schedule is off or
  its active block has no such value, the home fallback target is used.
- Schedule helpers support weekly blocks, so weekday/weekend and other
  day-specific periods can be configured in the helper itself.
- When the tracker is away, the away target replaces the daily schedule.
- The AC switches to heat when the room sensor is at or below the active target
  minus the start offset (2 °C by default).
- The AC switches off when the room sensor is at or above the active target
  plus the stop offset (1 °C by default).
- If heating reaches its maximum run time (60 minutes by default), the AC is
  switched off and the cooldown timer starts (30 minutes by default). At the
  end of the cooldown, heating can resume if the room is still cold enough.
- The Daikin's internal target is set to the room target plus the configurable
  AC offset while heating. Adjust that offset if the Daikin's own sensor stops
  heating too early.

## Setup

1. In **Settings → Devices & services → Helpers**, create two **Timer** helpers:
   one for maximum run time and one for cooldown. Their initial durations do
   not matter; the automation supplies the selected durations.
2. Import `daikin_room_heat_schedule.yaml` as an automation blueprint, or copy
   it to `config/blueprints/automation/` and reload automations.
3. Create an automation from the blueprint. Select the Daikin climate entity,
   room sensor, presence entity, and both timers.
4. In each Schedule helper block, set **Additional data** to a mapping such as
   `target_temperature: 20`. Use a different value for each period as needed.
   Adjust the away target, home fallback target, offsets, maximum run,
   cooldown, and AC setpoint offset in the blueprint settings.

The blueprint checks the room sensor and schedule once per minute, and also
reacts immediately to sensor, presence, climate, and timer changes. It assumes
the climate entity supports the `heat` and `off` HVAC modes. The Schedule
helper owns the timing and day-of-week rules; the blueprint only reads the
active block's target temperature.
