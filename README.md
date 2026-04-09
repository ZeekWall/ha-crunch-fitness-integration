# Crunch Fitness — Home Assistant Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)

A custom Home Assistant integration that pulls the class schedule for one or more Crunch Fitness locations directly from the Crunch API.

## Features

- Sensor per configured location showing the **next upcoming class** as its state
- Attributes include:
  - `next_class` — name, time, instructor, room, spots available
  - `today_classes` — all non-cancelled classes for today
  - `all_classes` — full week of classes
  - `today_count` / `total_this_week` counters
- Supports multiple locations (one config entry per club)
- Configurable via the UI — no YAML required

## Installation via HACS

1. In Home Assistant, open **HACS → Integrations**.
2. Click the three-dot menu (⋮) in the top-right and choose **Custom repositories**.
3. Paste `https://github.com/ZeekWall/ha-crunch-fitness-integration` and set the category to **Integration**.
4. Click **Add**, then search for **Crunch Fitness** and install it.
5. Restart Home Assistant.

## Setup

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **Crunch Fitness**.
3. Enter a friendly **Location Name** (e.g. `DeSoto`) and the numeric **Club ID**.

### Finding your Club ID

Open the Crunch class schedule page in your browser, open DevTools (F12), go to the **Network** tab, and filter for `schedule` or `club_id`. The numeric ID appears as a query parameter in the API request URL (e.g. `club_id=595`).

## Sensors

| Entity | State | Key Attributes |
|---|---|---|
| `sensor.crunch_<location>_schedule` | Next class name & time | `next_class`, `today_classes`, `all_classes` |

## License

MIT
