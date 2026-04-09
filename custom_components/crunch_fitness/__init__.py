"""Crunch Fitness custom integration for Home Assistant."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_CLUB_ID, CONF_LOCATION_NAME, DOMAIN
from .coordinator import CrunchFitnessCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["sensor"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a Crunch Fitness location from a UI config entry."""
    hass.data.setdefault(DOMAIN, {})

    coordinator = CrunchFitnessCoordinator(
        hass,
        club_id=entry.data[CONF_CLUB_ID],
        location_name=entry.data[CONF_LOCATION_NAME],
    )

    await coordinator.async_config_entry_first_refresh()

    if not coordinator.last_update_success:
        raise ConfigEntryNotReady(
            f"Could not fetch schedule for club {entry.data[CONF_CLUB_ID]}"
        )

    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry cleanly."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
