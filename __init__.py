"""The Sector Light Controller integration."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import entity_registry as er
from .const import DOMAIN

SERVICE_DEBUG = "debug"

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Sector Light Controller from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN].setdefault("entities", {})
    
    # Register update listener to update config entry options
    entry.async_on_unload(entry.add_update_listener(async_update_listener))
    
    async def handle_debug_service(call: ServiceCall) -> ServiceResponse:
        """Handle the debug service call."""
        entity_ids = call.data.get("entity_id", [])
        if isinstance(entity_ids, str):
            entity_ids = [entity_ids]
            
        results = {}
        entities = hass.data[DOMAIN].get("entities", {})
        
        # If no entity_id provided, debug ALL sectors
        target_entities = []
        if not entity_ids:
            target_entities = list(entities.values())
        else:
            for eid in entity_ids:
                if eid in entities:
                    target_entities.append(entities[eid])
                else:
                    # Fallback: search by entity_id
                    for entity in entities.values():
                        if entity.entity_id == eid:
                            target_entities.append(entity)
                            break
        
        for entity in target_entities:
            results[entity.entity_id] = entity.get_debug_info()
            
        return results

    if not hass.services.has_service(DOMAIN, SERVICE_DEBUG):
        hass.services.async_register(
            DOMAIN,
            SERVICE_DEBUG,
            handle_debug_service,
            supports_response=SupportsResponse.ONLY,
        )

    await hass.config_entries.async_forward_entry_setups(entry, ["binary_sensor"])
    return True

async def async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Update listener."""
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, ["binary_sensor"])
    return unload_ok
