# Inköpslista MCP för Home Assistant

En HACS-integration med ett medföljande Lovelace-kort för en separat installerad inkop-mcp-server. Integrationen visar antalet kvarvarande varor och kortet kan visa, lägga till, bocka av och ta bort varor i den aktiva listan. Home Assistant 2025.7 eller senare krävs.

## Installation

1. Öppna HACS och välj **Anpassade förråd** i menyn.
2. Lägg till `https://github.com/skalman77/inkop-mcp-hacs` med kategorin **Integration**. Installera **Inköpslista MCP**, exempelvis senaste versionen eller `main`.
3. Starta om Home Assistant. Välj **Inställningar → Enheter och tjänster → Lägg till integration**, sök efter **Inköpslista MCP** och ange din servers basadress, exempelvis `http://inkop-mcp.local:8000`.
4. Lägg till ett manuellt kort i din dashboard:

```yaml
type: custom:inkop-mcp-card
```

Välj kortet i kortväljaren eller använd YAML ovan. Finns flera instanser, lägg till `entity: sensor.din_inkopslista` med rätt sensors entitets-ID. Integrationen registrerar kortets JavaScript automatiskt. Efter uppdatering: starta om Home Assistant och ladda om webbläsaren. Om resurser hanteras i YAML och kortet inte visas, lägg till `/inkop_mcp/inkop-mcp-card.js?v=1.1.0` som JavaScript-modul i Lovelace-resurserna. Äldre kortkonfigurationer med `api_url` fungerar, men adressen används inte längre och kan tas bort.

Sensorn innehåller aktiva `items` och `last_synced`. En vanlig `todo`-entitet finns också för Home Assistants att-göra-panel och Assist. Via tjänsterna `inkop_mcp.add_item`, `inkop_mcp.remove_item`, `inkop_mcp.set_checked`, `inkop_mcp.archive_list` och `inkop_mcp.refresh` kan listan användas i automationer. Ange `entity_id` för att välja sensor när flera instanser finns. `add_item` tar `name` och valfritt `quantity` och `unit`; `remove_item` tar radens `id` eller ett entydigt `name`. Kända produktnamn matchas mot katalogen och använder som standard `st`; tvetydiga namn behöver väljas i kortet. Namn som inte finns i katalogen blir fritext. `set_checked` tar `id` och `checked`.

## Nätverk och säkerhet

Endast Home Assistant-servern behöver kunna nå inkop-mcp-servern. Kortet använder Home Assistants tillstånd och tjänster och behöver varken direkt åtkomst till API:et eller CORS-konfiguration. Serverns API har ingen inbyggd autentisering; skydda det med nätverksregler eller en reverse proxy med åtkomstkontroll. Sensorn uppdateras var 30:e sekund och visas som otillgänglig om servern inte kan nås.
