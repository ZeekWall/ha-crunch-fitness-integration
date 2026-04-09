"""Sensor platform for Crunch Fitness."""
from __future__ import annotations

from datetime import datetime, timedelta
import logging

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import CONF_CLUB_ID, CONF_LOCATION_NAME, DOMAIN
from .coordinator import CrunchFitnessCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Crunch Fitness sensors from a config entry."""
    coordinator: CrunchFitnessCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([CrunchLocationSensor(coordinator, entry)])


def _parse_local_dt(raw_time: str) -> datetime | None:
    """Parse an API timestamp into a timezone-aware local datetime.

    The API returns local club time but incorrectly appends a Z (UTC) suffix.
    Strip the Z to recover the true local time as a naive datetime, then use
    dt_util.as_local() to attach (not convert) the HA-configured timezone.
    """
    if not raw_time:
        return None
    try:
        naive = datetime.fromisoformat(raw_time.replace(".000Z", "").replace("Z", ""))
        return dt_util.as_local(naive)
    except (ValueError, TypeError):
        return None


def _fmt_class(c: dict) -> dict:
    """Flatten a raw API class object into a clean, serializable dict."""
    local_dt = _parse_local_dt(c.get("local_start_time") or "")
    return {
        "id": c.get("id"),
        "name": c.get("name"),
        "category": c.get("category"),
        "room": c.get("room"),
        "duration_min": c.get("duration"),
        "date": local_dt.date().isoformat() if local_dt else (c.get("local_start_time") or "")[:10],
        "local_start_time": c.get("local_start_time"),
        "local_time": local_dt.strftime("%H:%M") if local_dt else (c.get("local_start_time") or "")[11:16],
        "end_time": c.get("end_time"),
        "instructor": (
            c["instructors"][0]["full_name"]
            if c.get("instructors")
            else "TBD"
        ),
        "spots_available": c.get("spots_available"),
        "total_spots": c.get("total_spots"),
        "bookable": c.get("bookable"),
        "cancelled": c.get("cancelled", False),
        "late_cancel": c.get("late_cancel", False),
        "availability": c.get("availability"),
        "description": c.get("description"),
        "program_id": c.get("program_id"),
        "category_id": c.get("category_id"),
    }


class CrunchLocationSensor(CoordinatorEntity, SensorEntity):
    """
    One sensor per configured Crunch Fitness location.

    State  : name + local time of the next upcoming class.
    Attributes:
      - all_classes        full week of classes (raw + formatted)
      - today_classes      today's non-cancelled classes
      - next_class         dict with details of the next upcoming class
      - total_this_week    count of all classes in the window
      - location / club_id for reference
    """

    def __init__(
        self,
        coordinator: CrunchFitnessCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"crunch_{coordinator.club_id}_schedule"
        self._attr_name = f"Crunch {coordinator.location_name} Schedule"
        self._attr_icon = "mdi:dumbbell"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, str(self.coordinator.club_id))},
            name=f"Crunch Fitness – {self.coordinator.location_name}",
            manufacturer="Crunch Fitness",
            model="Class Schedule",
        )

    @property
    def native_value(self) -> str:
        next_c = self._next_class()
        if not next_c:
            return "No upcoming classes"
        return f"{next_c['name']} @ {next_c['local_time']}"

    @property
    def extra_state_attributes(self) -> dict:
        raw = self.coordinator.data or []
        today = dt_util.now().date().isoformat()

        all_classes = [_fmt_class(c) for c in raw]
        today_classes = [
            c for c in all_classes
            if c["date"] == today and not c["cancelled"]
        ]
        next_c = self._next_class()

        return {
            "club_id": self.coordinator.club_id,
            "location": self.coordinator.location_name,
            "total_this_week": len(all_classes),
            "today_count": len(today_classes),
            "next_class": next_c,
            "today_classes": today_classes,
            "all_classes": all_classes,
            "last_updated": dt_util.now().isoformat(),
        }

    def _next_class(self) -> dict | None:
        """Return the current or next upcoming non-cancelled class."""
        now = dt_util.now()
        upcoming = []
        for c in (self.coordinator.data or []):
            if c.get("cancelled"):
                continue
            raw_time = c.get("local_start_time", "")
            try:
                start = _parse_local_dt(raw_time)
                if start is None:
                    continue
                duration_min = c.get("duration") or 0
                end = start + timedelta(minutes=duration_min)
                if end > now:
                    upcoming.append((start, c))
            except (ValueError, TypeError):
                continue
        if not upcoming:
            return None
        upcoming.sort(key=lambda x: x[0])
        return _fmt_class(upcoming[0][1])
