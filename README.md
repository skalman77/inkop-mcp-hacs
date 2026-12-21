# Inköpslista MCP för Home Assistant

En HACS-integration med ett medföljande Lovelace-kort för en separat installerad inkop-mcp-server. Integrationen visar antalet kvarvarande varor och kortet kan visa, lägga till, bocka av och ta bort varor i den aktiva listan. Home Assistant 2025.7 eller senare krävs.

## Installation

1. Öppna HACS och välj **Anpassade förråd** i menyn.
2. Lägg till `https://github.com/skalman77/inkop-mcp-hacs` med kategorin **Integration**. Installera **Inköpslista MCP**, exempelvis senaste versionen eller `main`.
3. Starta om Home Assistant. Välj **Inställningar → Enheter och tjänster → Lägg till integration**, sök efter **Inköpslista MCP** och ange din servers basadress, exempelvis `http://inkop-mcp.local:8000`.
4. Lägg till ett manuellt kort i din dashboard:

```yaml
type: custom:inkop-mcp-card
api_url: http://inkop-mcp.local:8000
refresh_interval: 30
```

Använd serverns verkliga adress i integrationen och kortet; exemplet kräver att värdnamnet går att slå upp. `refresh_interval` är valfritt och anges i sekunder, minst 10. Integrationen registrerar kortets JavaScript automatiskt. Ladda om webbläsaren efter installation eller uppdatering. Om resurser hanteras i YAML och kortet inte visas, lägg till `/inkop_mcp/inkop-mcp-card.js?v=1.0.0` som JavaScript-modul i Lovelace-resurserna.

## Nätverk och säkerhet

Kortet anropar API:et från webbläsaren. Tillåt därför Home Assistants exakta sidorigin i serverns `CORS_ORIGINS`, exempelvis `https://homeassistant.example.org`. Om Home Assistant använder HTTPS behöver även API:et vara tillgängligt via HTTPS. Serverns API har ingen inbyggd autentisering; skydda det med nätverksregler eller en reverse proxy med åtkomstkontroll. Sensorn uppdateras var 30:e sekund och visas som otillgänglig om servern inte kan nås.
