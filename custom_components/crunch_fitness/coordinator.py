from datetime import timedelta
import logging

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import API_BASE, DAYS_AHEAD, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class CrunchFitnessCoordinator(DataUpdateCoordinator):
    """Fetches the full class schedule for one Crunch Fitness location."""

    def __init__(self, hass: HomeAssistant, club_id: int, location_name: str) -> None:
        self.club_id = club_id
        self.location_name = location_name
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{club_id}",
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )

    async def _async_update_data(self) -> list[dict]:
        # Use local midnight as range_start so the API returns all of today's
        # classes (including any already in progress). The API treats these
        # parameters as local time despite the Z suffix, consistent with how
        # it returns local_start_time values.
        today_start = dt_util.start_of_local_day()
        end = dt_util.now() + timedelta(days=DAYS_AHEAD)
        url = (
            f"{API_BASE}"
            f"?club_id={self.club_id}"
            f"&range_start={today_start.strftime('%Y-%m-%dT00:00:00.000Z')}"
            f"&range_end={end.strftime('%Y-%m-%dT23:59:59.000Z')}"
            f"&local=true"
        )
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url, timeout=aiohttp.ClientTimeout(total=15)
                ) as resp:
                    resp.raise_for_status()
                    data = await resp.json()
                    _LOGGER.debug(
                        "Fetched %d classes for %s (club %s)",
                        len(data),
                        self.location_name,
                        self.club_id,
                    )
                    return data
        except aiohttp.ClientResponseError as err:
            raise UpdateFailed(
                f"HTTP error fetching schedule for {self.location_name}: {err.status}"
            ) from err
        except aiohttp.ClientError as err:
            raise UpdateFailed(
                f"Network error fetching schedule for {self.location_name}: {err}"
            ) from err
        except Exception as err:
            raise UpdateFailed(
                f"Unexpected error for {self.location_name}: {err}"
            ) from err
