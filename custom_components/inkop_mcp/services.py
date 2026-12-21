"""Home Assistant actions for an active shopping list."""
import math

import voluptuous as vol
from homeassistant.exceptions import ServiceValidationError

from .const import DOMAIN


def positive_quantity(value):
    value = vol.Coerce(float)(value)
    if not math.isfinite(value) or not 0 < value <= 100000000:
        raise vol.Invalid('Antalet måste vara ett ändligt positivt tal')
    return value


TEXT = vol.All(str, str.strip, vol.Length(min=1, max=200))
TARGET = {vol.Optional('entity_id'): str, vol.Optional('config_entry_id'): str}
SCHEMAS = {
    'add_item': vol.Schema({**TARGET, vol.Required('name'): TEXT,
                            vol.Optional('quantity', default=1): positive_quantity,
                            vol.Optional('unit'): vol.All(str, str.strip, vol.Length(min=1, max=30)),
                            vol.Optional('product_id'): vol.All(vol.Coerce(int), vol.Range(min=1))}),
    'remove_item': vol.Schema({**TARGET, vol.Optional('id'): vol.All(vol.Coerce(int), vol.Range(min=1)),
                               vol.Optional('name'): TEXT}),
    'set_checked': vol.Schema({**TARGET, vol.Required('id'): vol.All(vol.Coerce(int), vol.Range(min=1)),
                               vol.Required('checked'): bool}),
    'archive_list': vol.Schema(TARGET),
    'refresh': vol.Schema(TARGET),
}


def async_register_services(hass):
    def coordinator_for(data):
        coordinators = hass.data.get(DOMAIN, {})
        entry_id = data.get('config_entry_id')
        if entity_id := data.get('entity_id'):
            state = hass.states.get(entity_id)
            if not state or not (sensor_entry := state.attributes.get('inkop_mcp_entry_id')):
                raise ServiceValidationError('Välj en sensor från Inköpslista MCP')
            if entry_id and entry_id != sensor_entry:
                raise ServiceValidationError('Entiteten och konfigurationsposten matchar inte')
            entry_id = sensor_entry
        if entry_id:
            if entry_id not in coordinators:
                raise ServiceValidationError('Integrationen är inte tillgänglig')
            return coordinators[entry_id]
        if len(coordinators) != 1:
            raise ServiceValidationError('Ange entity_id när flera eller inga integrationer finns')
        return next(iter(coordinators.values()))

    async def handle(call):
        data = call.data
        coordinator = coordinator_for(data)
        if call.service == 'add_item':
            await coordinator.add_item(data['name'], data['quantity'], data.get('unit'), data.get('product_id'))
        elif call.service == 'remove_item':
            if ('id' in data) == ('name' in data):
                raise ServiceValidationError('Ange antingen id eller name')
            await coordinator.remove_item(data.get('id'), data.get('name'))
        elif call.service == 'set_checked':
            await coordinator.set_checked(data['id'], data['checked'])
        elif call.service == 'archive_list':
            await coordinator.archive_list()
        elif call.service == 'refresh':
            await coordinator.async_refresh()

    for name, schema in SCHEMAS.items():
        if not hass.services.has_service(DOMAIN, name):
            hass.services.async_register(DOMAIN, name, handle, schema=schema)
