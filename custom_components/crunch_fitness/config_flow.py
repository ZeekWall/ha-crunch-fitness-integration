"""Config flow for Crunch Fitness integration."""
from __future__ import annotations

import logging
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
import homeassistant.helpers.config_validation as cv

from .const import API_BASE, CONF_CLUB_ID, CONF_LOCATION_NAME, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_LOCATION_NAME): cv.string,
        vol.Required(CONF_CLUB_ID): vol.Coerce(int),
    }
)


async def validate_club_id(hass: HomeAssistant, club_id: int) -> None:
    """Hit the API with the given club_id to confirm it returns data."""
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    end = now + timedelta(days=1)
    url = (
        f"{API_BASE}"
        f"?club_id={club_id}"
        f"&range_start={now.strftime('%Y-%m-%dT%H:%M:%S.000Z')}"
        f"&range_end={end.strftime('%Y-%m-%dT23:59:59.000Z')}"
        f"&local=true"
    )
    async with aiohttp.ClientSession() as session:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            resp.raise_for_status()
            data = await resp.json()
            if not isinstance(data, list):
                raise ValueError("Unexpected API response format")


class CrunchFitnessConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Crunch Fitness."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step shown in the UI."""
        errors: dict[str, str] = {}

        if user_input is not None:
            club_id = user_input[CONF_CLUB_ID]
            location_name = user_input[CONF_LOCATION_NAME].strip()

            # Prevent duplicate entries for the same club_id
            await self.async_set_unique_id(str(club_id))
            self._abort_if_unique_id_configured()

            try:
                await validate_club_id(self.hass, club_id)
            except aiohttp.ClientResponseError:
                errors["base"] = "cannot_connect"
            except aiohttp.ClientError:
                errors["base"] = "cannot_connect"
            except ValueError:
                errors[CONF_CLUB_ID] = "invalid_club_id"
            except Exception:  # pylint: disable=broad-except
                _LOGGER.exception("Unexpected error validating club ID %s", club_id)
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=f"Crunch Fitness – {location_name}",
                    data={
                        CONF_CLUB_ID: club_id,
                        CONF_LOCATION_NAME: location_name,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
            description_placeholders={
                "example_name": "DeSoto",
                "example_id": "595",
            },
        )
