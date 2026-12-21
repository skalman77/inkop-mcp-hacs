"""Home Assistant integration for an existing inkop-mcp service."""
import asyncio
import logging
from datetime import timedelta
from pathlib import Path

import aiohttp
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.const import CONF_URL, Platform
from homeassistant.core import CoreState, EVENT_HOMEASSISTANT_STARTED
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import get_active
from .const import CARD_URL, DOMAIN
from .frontend import async_register_resource

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR]


async def async_setup(hass, config):
    """Serve the card once and register it after Lovelace has started."""
    static_key = f'{DOMAIN}_static_registered'
    if not hass.data.get(static_key):
        await hass.http.async_register_static_paths([
            StaticPathConfig('/inkop_mcp', str(Path(__file__).parent / 'www'), False)
        ])
        hass.data[static_key] = True
    setup_key = f'{DOMAIN}_card_registration_started'
    if hass.data.get(setup_key):
        return True
    hass.data[setup_key] = True

    async def register_card(_event=None):
        try:
            resources = hass.data[LOVELACE_DATA].resources
            if await async_register_resource(resources):
                return
            _LOGGER.warning('Lovelace resources are YAML-managed; loading the card as an extra frontend module')
        except Exception:
            _LOGGER.exception('Could not register the Lovelace resource; loading the card as an extra frontend module')
        add_extra_js_url(hass, CARD_URL)

    if hass.state == CoreState.running:
        await register_card()
    else:
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, register_card)
    return True


class InkopCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(seconds=30))
        self.session = async_get_clientsession(hass)
        self.url = entry.data[CONF_URL]

    async def _async_update_data(self):
        try:
            return await get_active(self.session, self.url)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as error:
            raise UpdateFailed(f'Kunde inte hämta inköpslistan: {error}') from error


async def async_setup_entry(hass, entry):
    coordinator = InkopCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id, None)
        return True
    return False
