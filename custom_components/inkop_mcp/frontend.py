"""Register the bundled dashboard card without replacing other resources."""
from .const import CARD_PATH, CARD_URL


async def async_register_resource(resources):
    """Return False for read-only YAML resources; otherwise create or update ours."""
    if not callable(getattr(resources, 'async_create_item', None)):
        return False
    # In older HA versions async_items() does not load storage by itself.
    # Loading first prevents accidentally overwriting existing dashboard resources.
    await resources.async_get_info()
    for item in resources.async_items():
        if item.get('url', '').split('?', 1)[0] == CARD_PATH:
            if item.get('url') != CARD_URL or item.get('type') != 'module':
                await resources.async_update_item(item['id'], {'res_type': 'module', 'url': CARD_URL})
            return True
    await resources.async_create_item({'res_type': 'module', 'url': CARD_URL})
    return True
