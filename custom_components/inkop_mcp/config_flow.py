"""Set up the local shopping-list integration from the Home Assistant UI."""
import asyncio

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_URL
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import get_active, normalize_url
from .const import DEFAULT_URL, DOMAIN


class InkopConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors['base'] = 'invalid_url'
            else:
                try:
                    await get_active(async_get_clientsession(self.hass), url)
                except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
                    errors['base'] = 'cannot_connect'
                else:
                    await self.async_set_unique_id(url)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(title='Inköpslista', data={CONF_URL: url})
        return self.async_show_form(
            step_id='user',
            data_schema=vol.Schema({vol.Required(CONF_URL, default=(user_input or {}).get(CONF_URL, DEFAULT_URL)): str}),
            errors=errors,
        )
