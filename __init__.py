"""The Sector Light Controller integration."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from .const import DOMAIN

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Sector Light Controller from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    
    # Register update listener to update config entry options
    entry.async_on_unload(entry.add_update_listener(async_update_listener))
    
    await hass.config_entries.async_forward_entry_setups(entry, ["binary_sensor"])
    return True

async def async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Update listener."""
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, ["binary_sensor"])
    return unload_ok
