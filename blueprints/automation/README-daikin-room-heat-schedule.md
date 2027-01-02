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
- The climate entity's target is kept equal to the active automation target,
  including while the AC is off.
- After starting, the AC stays in heat mode for at least 15 minutes by default.
  A maximum run limit or invalid room sensor can stop it sooner.
- At or above the active target plus the stop offset (1 °C by default), the AC
  switches off once its minimum on time has elapsed. The minimum off time is
  15 minutes by default after a normal stop.
- If configured and the climate entity supports `fan_only`, it can run in fan
  mode for the selected number of minutes after the stop threshold, then turn
  off. A value of 0 disables this.
- If heating reaches its maximum run time (60 minutes by default), the AC is
  switched off and the off timer starts for 30 minutes by default. At the end
  of the off time, heating can resume if the room is still cold enough.
- When the selected manual-mode helper is on, the automation does not control
  the AC or change its timers. Turn it off to resume automatic control.
- In automatic mode, if the AC is turned on manually, its minimum on time is
  measured from the climate entity's transition into heat mode before the
  automation can switch it off at the stop threshold.
- If any selected window or door sensor is open, heating is stopped and held
  off until all selected sensors close.
- The selected status helper reports heating, fan-only, manual mode, window
  open, sensor unavailable, and minimum off time.

## Setup

1. In **Settings → Devices & services → Helpers**, create three **Timer**
   helpers: maximum run, minimum off, and fan-only. Their initial durations do
   not matter; the automation supplies the selected durations. Enable timer
   state restoration if that option is available.
2. Create an **Input boolean** for manual mode and an **Input text** helper for
   status. Window or door binary sensors are optional; select one or more if
   available.
3. Import `daikin_room_heat_schedule.yaml` as an automation blueprint, or copy
   it to `config/blueprints/automation/` and reload automations.
4. Create an automation from the blueprint. Select the Daikin climate entity,
   room sensor, presence entity, Schedule helper, all three timers, manual-mode
   helper, status helper, and optional window sensors.
5. In each Schedule helper block, set **Additional data** to a mapping such as
   `target_temperature: 20`. Use a different value for each period as needed.
   Adjust the away target, home fallback target, thresholds, minimum on/off
   times, maximum run, maximum-run off time, and optional fan-only duration in
   the blueprint settings. Keep the maximum run longer than the minimum on
   time.

The blueprint checks the room sensor and schedule once per minute, and also
reacts immediately to sensor, presence, climate, and timer changes. It assumes
the climate entity supports the `heat` and `off` HVAC modes. Fan-only is used
only if listed in the climate entity's supported modes. The Schedule helper
owns the timing and day-of-week rules; the blueprint only reads the active
block's target temperature.
