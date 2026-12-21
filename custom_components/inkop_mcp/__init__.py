"""Home Assistant integration for an existing inkop-mcp service."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import aiohttp
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.const import CONF_URL, Platform
from homeassistant.core import CoreState, EVENT_HOMEASSISTANT_STARTED
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import get_active, get_collection, mutate
from .const import CARD_URL, DOMAIN
from .frontend import async_register_resource

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.TODO]


async def async_setup(hass, config):
    """Serve the card once and register it after Lovelace has started."""
    from .services import async_register_services
    async_register_services(hass)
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
        self.operation_lock = asyncio.Lock()

    async def _async_update_data(self):
        try:
            active, units, products = await asyncio.gather(
                get_active(self.session, self.url), get_collection(self.session, self.url, 'units'),
                get_collection(self.session, self.url, 'products'),
            )
            return {'list': active, 'units': units, 'products': products,
                    'last_synced': datetime.now(timezone.utc).isoformat()}
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as error:
            raise UpdateFailed(f'Kunde inte hämta inköpslistan: {error}') from error

    async def add_item(self, name, quantity=1, unit=None, product_id=None):
        async with self.operation_lock:
            products = await self._collection('products')
            if product_id is not None:
                matches = [p for p in products if p.get('id') == product_id]
                if len(matches) != 1:
                    raise ServiceValidationError('Produkten finns inte längre')
            else:
                matches = [p for p in products if p.get('name', '').casefold() == name.strip().casefold()]
                if len(matches) > 1:
                    raise ServiceValidationError('Flera produkter har samma namn; välj produkt i kortet')
            product = matches[0] if matches else None
            payload = {'quantity': quantity, 'unit': unit or 'st'}
            payload['product_id' if product else 'free_text'] = product['id'] if product else name.strip()
            await self._mutate('POST', '/lists/active/items', payload)

    async def remove_item(self, item_id=None, name=None):
        async with self.operation_lock:
            item = await self._find_item(item_id, name)
            await self._mutate('DELETE', f"/items/{item['id']}")

    async def set_checked(self, item_id, checked):
        async with self.operation_lock:
            item = await self._find_item(item_id, None)
            await self._mutate('PATCH', f"/items/{item['id']}", {'is_checked': checked})

    async def update_todo(self, item_id, name, checked):
        async with self.operation_lock:
            item = await self._find_item(item_id, None)
            current = (item.get('product') or {}).get('name') or item.get('free_text')
            changes = {'is_checked': checked}
            if name != current:
                changes['free_text'] = name
            await self._mutate('PATCH', f"/items/{item['id']}", changes)

    async def archive_list(self):
        async with self.operation_lock:
            active = await self._active()
            await self._mutate('POST', f"/lists/{active['id']}/archive")

    async def _active(self):
        try:
            return await get_active(self.session, self.url)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as error:
            raise HomeAssistantError(f'Kunde inte hämta inköpslistan: {error}') from error

    async def _collection(self, name):
        try:
            return await get_collection(self.session, self.url, name)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as error:
            raise HomeAssistantError(f'Kunde inte hämta {name}: {error}') from error

    async def _find_item(self, item_id, name):
        active = await self._active()
        if item_id is not None:
            matches = [item for item in active['items'] if item.get('id') == item_id]
        else:
            matches = [item for item in active['items']
                       if ((item.get('product') or {}).get('name') or item.get('free_text') or '').casefold() == name.strip().casefold()]
        if len(matches) != 1:
            raise ServiceValidationError('Raden saknas eller namnet är tvetydigt; ange radens ID')
        return matches[0]

    async def _mutate(self, method, path, data=None):
        try:
            await mutate(self.session, self.url, method, path, data)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as error:
            raise HomeAssistantError(f'Kunde inte ändra inköpslistan: {error}') from error
        await self.async_refresh()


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
