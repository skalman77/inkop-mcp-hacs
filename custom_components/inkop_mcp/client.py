"""Small client shared by the integration and its config flow."""
from urllib.parse import urlsplit, urlunsplit


def normalize_url(value: str) -> str:
    url = value.strip().rstrip('/')
    parts = urlsplit(url)
    if parts.scheme not in ('http', 'https') or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError('Ange en giltig HTTP- eller HTTPS-adress utan inloggningsuppgifter')
    _ = parts.port  # Reject malformed ports before attempting a connection.
    path = parts.path.rstrip('/')
    if path.endswith('/api'):
        path = path[:-4]
    return urlunsplit((parts.scheme, parts.netloc, path, '', ''))


async def get_active(session, base_url: str) -> dict:
    async with session.get(f'{base_url}/api/lists/active', timeout=10) as response:
        response.raise_for_status()
        data = await response.json()
    if (not isinstance(data, dict) or data.get('status') != 'active' or not isinstance(data.get('items'), list)
            or any(not isinstance(item, dict) for item in data['items'])):
        raise ValueError('Ogiltigt svar från inköpslistan')
    return data


async def get_collection(session, base_url: str, name: str) -> list[dict]:
    async with session.get(f'{base_url}/api/{name}', timeout=10) as response:
        response.raise_for_status()
        data = await response.json()
    if not isinstance(data, list) or any(not isinstance(item, dict) for item in data):
        raise ValueError(f'Ogiltigt svar för {name}')
    return data


async def mutate(session, base_url: str, method: str, path: str, data=None):
    async with session.request(method, f'{base_url}/api{path}', json=data, timeout=10) as response:
        response.raise_for_status()
