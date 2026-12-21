"""Expose the number and contents of unchecked shopping-list items."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ShoppingListSensor(hass.data[DOMAIN][entry.entry_id], entry.entry_id)])


class ShoppingListSensor(CoordinatorEntity, SensorEntity):
    _attr_name = 'Inköpslista kvar'
    _attr_icon = 'mdi:cart-outline'
    _attr_native_unit_of_measurement = 'varor'

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator)
        self._attr_unique_id = f'{entry_id}_remaining'
        self.entry_id = entry_id

    @property
    def native_value(self):
        return sum(not item.get('is_checked', False) for item in self.coordinator.data['list']['items'])

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        return {'items': data['list']['items'], 'products': data['products'], 'units': data['units'],
                'last_synced': data['last_synced'], 'inkop_mcp_entry_id': self.entry_id}
