"""Expose the active list through Home Assistant's native to-do API."""
from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ShoppingTodo(hass.data[DOMAIN][entry.entry_id], entry.entry_id)])


class ShoppingTodo(CoordinatorEntity, TodoListEntity):
    _attr_name = 'Inköpslista'
    _attr_supported_features = (TodoListEntityFeature.CREATE_TODO_ITEM |
                                TodoListEntityFeature.UPDATE_TODO_ITEM |
                                TodoListEntityFeature.DELETE_TODO_ITEM)

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator)
        self._attr_unique_id = f'{entry_id}_todo'

    @property
    def todo_items(self):
        return [TodoItem(uid=str(item['id']),
                         summary=(item.get('product') or {}).get('name') or item.get('free_text') or '',
                         status=TodoItemStatus.COMPLETED if item.get('is_checked') else TodoItemStatus.NEEDS_ACTION)
                for item in self.coordinator.data['list']['items']]

    async def async_create_todo_item(self, item):
        if not item.summary or not item.summary.strip():
            raise ServiceValidationError('Ange en vara')
        await self.coordinator.add_item(item.summary.strip())

    async def async_update_todo_item(self, item):
        if not item.summary or not item.summary.strip() or item.status not in (TodoItemStatus.COMPLETED, TodoItemStatus.NEEDS_ACTION):
            raise ServiceValidationError('Ange en vara och giltig status')
        try:
            ident = int(item.uid)
        except (TypeError, ValueError) as error:
            raise ServiceValidationError('Ogiltigt rad-ID') from error
        await self.coordinator.update_todo(ident, item.summary.strip(), item.status == TodoItemStatus.COMPLETED)

    async def async_delete_todo_items(self, uids):
        try:
            ids = [int(uid) for uid in uids]
        except (TypeError, ValueError) as error:
            raise ServiceValidationError('Ogiltigt rad-ID') from error
        for ident in ids:
            await self.coordinator.remove_item(ident)
