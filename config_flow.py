```python
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from .const import (
    DOMAIN, CONF_TRIGGER_SENSORS, CONF_LIGHT_ENTITIES, CONF_CONTEXT_ENTITY,
    CONF_CONDITION_ENTITIES,
    CONF_OFF_DELAY,
    CONF_CONTEXT_MAPPING,
)

class SectorLightConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Sector Light Controller."""

    VERSION = 1
    
    def __init__(self):
        """Initialize flow."""
        self._data = {}

    async def async_step_user(self, user_input=None):
        """Handle the initial step."""
        if user_input is not None:
            self._data = user_input
            if user_input.get(CONF_CONTEXT_ENTITY):
                return await self.async_step_mapping()
            return self.async_create_entry(title=user_input["name"], data=self._data)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required("name"): str,
                vol.Required(CONF_TRIGGER_SENSORS): selector.EntitySelector(
                    {"multiple": True, "domain": ["binary_sensor", "sensor", "input_boolean"]}
                ),
                vol.Required(CONF_LIGHT_ENTITIES): selector.EntitySelector(
                    {"multiple": True, "domain": ["light", "group", "fan", "switch", "binary_sensor"]}
                ),
                vol.Optional(CONF_CONTEXT_ENTITY): selector.EntitySelector(
                    {"domain": ["sensor", "input_select", "select"]}
                ),
                vol.Optional(CONF_CONDITION_ENTITIES): selector.EntitySelector(
                    {"multiple": True}
                ),
                vol.Required(CONF_OFF_DELAY, default=120): int,
            })
        )

    async def async_step_mapping(self, user_input=None):
        """Step to map context states to scenes."""
        context_entity = self._data[CONF_CONTEXT_ENTITY]
        
        # Mögliche Zustände ermitteln
        states = []
        if context_entity == "sensor.daylight_phase":
            states = ["NIGHT", "DAWN", "DUSK", "DAY", "DARKENING", "CLOUDY"]
        else:
            state_obj = self.hass.states.get(context_entity)
            if state_obj and "options" in state_obj.attributes:
                states = state_obj.attributes["options"]
            else:
                states = ["default"]

        if user_input is not None:
            self._data[CONF_CONTEXT_MAPPING] = user_input
            return self.async_create_entry(title=self._data["name"], data=self._data)

        mapping_schema = {}
        for state in states:
            mapping_schema[vol.Optional(state)] = selector.EntitySelector(
                {"domain": "scene"}
            )

        return self.async_show_form(
            step_id="mapping",
            description_placeholders={"context_entity": context_entity},
            data_schema=vol.Schema(mapping_schema)
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Get the options flow for this handler."""
        return SectorLightOptionsFlowHandler(config_entry)

class SectorLightOptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options flow for Sector Light Controller."""

    def __init__(self, config_entry):
        """Initialize options flow."""
        self._config_entry = config_entry
        self._data = {}

    async def async_step_init(self, user_input=None):
        """Manage the options."""
        if user_input is not None:
            self._data = user_input
            if self._config_entry.data.get(CONF_CONTEXT_ENTITY):
                return await self.async_step_mapping()
            return self.async_create_entry(title="", data=self._data)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(CONF_TRIGGER_SENSORS, default=self._config_entry.data.get(CONF_TRIGGER_SENSORS)): selector.EntitySelector(
                    {"multiple": True, "domain": ["binary_sensor", "sensor", "input_boolean"]}
                ),
                vol.Required(CONF_LIGHT_ENTITIES, default=self._config_entry.data.get(CONF_LIGHT_ENTITIES)): selector.EntitySelector(
                    {"multiple": True, "domain": ["light", "group", "fan", "switch", "binary_sensor"]}
                ),
                vol.Optional(CONF_CONDITION_ENTITIES, default=self._config_entry.data.get(CONF_CONDITION_ENTITIES, [])): selector.EntitySelector(
                    {"multiple": True}
                ),
                vol.Required(CONF_OFF_DELAY, default=self._config_entry.data.get(CONF_OFF_DELAY, 120)): int,
            })
        )

    async def async_step_mapping(self, user_input=None):
        """Step to map context states to scenes."""
        context_entity = self._config_entry.data[CONF_CONTEXT_ENTITY]
        
        states = []
        if context_entity == "sensor.daylight_phase":
            states = ["NIGHT", "DAWN", "DUSK", "DAY", "DARKENING", "CLOUDY"]
        else:
            state_obj = self.hass.states.get(context_entity)
            if state_obj and "options" in state_obj.attributes:
                states = state_obj.attributes["options"]
            else:
                states = ["default"]

        if user_input is not None:
            self._data[CONF_CONTEXT_MAPPING] = user_input
            return self.async_create_entry(title="", data=self._data)

        current_mapping = self._config_entry.data.get(CONF_CONTEXT_MAPPING, {})
        mapping_schema = {}
        for state in states:
            mapping_schema[vol.Optional(state, default=current_mapping.get(state))] = selector.EntitySelector(
                {"domain": "scene"}
            )

        return self.async_show_form(
            step_id="mapping",
            description_placeholders={"context_entity": context_entity},
            data_schema=vol.Schema(mapping_schema)
        )

