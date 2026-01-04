"""Binary sensor platform for Sector Light Controller."""
import asyncio
import logging
from datetime import timedelta

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.scene import DOMAIN as SCENE_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    STATE_ON,
    STATE_OFF,
    STATE_UNKNOWN,
    STATE_UNAVAILABLE,
)
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.restore_state import RestoreEntity

from .const import (
    DOMAIN,
    CONF_TRIGGER_SENSORS,
    CONF_LIGHT_ENTITIES,
    CONF_CONTEXT_ENTITY,
    CONF_CONDITION_ENTITIES,
    CONF_OFF_DELAY,
    CONF_CONTEXT_MAPPING,
)

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass, entry, async_add_entities):
    """Set up the binary sensor platform."""
    async_add_entities([SectorBinarySensor(hass, entry)])

class SectorBinarySensor(BinarySensorEntity, RestoreEntity):
    """Representation of a Sector."""

    def __init__(self, hass, entry):
        """Initialize the sector."""
        self.hass = hass
        self._entry = entry
        self._attr_name = entry.title
        self._attr_unique_id = f"{entry.entry_id}_active"
        
        self._is_active = False
        self._snapshot_id = f"snapshot_{entry.entry_id}".replace("-", "_").lower()
        self._off_timer_task = None
        
        # Merge data and options
        config = {**entry.data, **entry.options}
        
        self._triggers = config.get(CONF_TRIGGER_SENSORS, [])
        self._targets = config.get(CONF_LIGHT_ENTITIES, [])
        self._context_entity = config.get(CONF_CONTEXT_ENTITY)
        self._conditions = config.get(CONF_CONDITION_ENTITIES, [])
        self._off_delay = config.get(CONF_OFF_DELAY, 120)
        self._context_mapping = config.get(CONF_CONTEXT_MAPPING, {})

    @property
    def is_on(self):
        """Return true if the sector is active."""
        return self._is_active

    async def async_added_to_hass(self):
        """Handle added to Hass."""
        await super().async_added_to_hass()
        
        # Register entity for debug service
        self.hass.data[DOMAIN]["entities"][self.entity_id] = self
        
        # Track triggers
        self.async_on_remove(
            async_track_state_change_event(
                self.hass, self._triggers, self._handle_trigger_change
            )
        )
        
        # If context changes while active, update the scene
        if self._context_entity:
            self.async_on_remove(
                async_track_state_change_event(
                    self.hass, [self._context_entity], self._handle_context_change
                )
            )
            
        # Initial check if we should be active
        if self._any_trigger_active() and self._check_conditions():
            _LOGGER.info("Sector %s is active on startup/setup", self.name)
            await self._activate_sector()

    async def async_will_remove_from_hass(self):
        """Handle removal from Hass."""
        if self.entity_id in self.hass.data[DOMAIN]["entities"]:
            del self.hass.data[DOMAIN]["entities"][self.entity_id]
        await super().async_will_remove_from_hass()

    def get_debug_info(self):
        """Return debug information for this sector."""
        config = {
            "triggers": self._triggers,
            "conditions": self._conditions,
            "context_entity": self._context_entity,
            "off_delay": self._off_delay,
            "targets": self._targets,
        }
        
        trigger_states = {}
        for eid in self._triggers:
            state = self.hass.states.get(eid)
            trigger_states[eid] = state.state if state else "unknown"
            
        condition_states = {}
        for eid in self._conditions:
            state = self.hass.states.get(eid)
            condition_states[eid] = state.state if state else "unknown"
            
        context_state = "unknown"
        if self._context_entity:
            state = self.hass.states.get(self._context_entity)
            context_state = state.state if state else "unknown"
            
        mapped_scene = self._context_mapping.get(context_state) or self._context_mapping.get("default")
        
        return {
            "name": self.name,
            "is_active": self._is_active,
            "any_trigger_active": self._any_trigger_active(),
            "conditions_met": self._check_conditions(),
            "context_state": context_state,
            "expected_scene": mapped_scene,
            "trigger_states": trigger_states,
            "condition_states": condition_states,
            "off_timer_running": self._off_timer_task is not None,
            "config": config,
        }

    def _check_conditions(self):
        """Check if all conditions are met."""
        for entity_id in self._conditions:
            state = self.hass.states.get(entity_id)
            if state and state.state not in (STATE_ON, "home"):
                _LOGGER.debug("Condition not met for %s: %s is %s", self.name, entity_id, state.state)
                return False
        return True

    def _any_trigger_active(self):
        """Check if any trigger is currently ON."""
        for entity_id in self._triggers:
            state = self.hass.states.get(entity_id)
            if state and state.state == STATE_ON:
                return True
        return False

    async def _handle_trigger_change(self, event):
        """Handle change in trigger sensors."""
        is_triggered = self._any_trigger_active()
        _LOGGER.debug("Trigger change for %s: active=%s", self.name, is_triggered)
        
        if is_triggered:
            # Cancel off-timer if running
            if self._off_timer_task:
                _LOGGER.debug("Cancelling off-timer for %s", self.name)
                self._off_timer_task.cancel()
                self._off_timer_task = None
            
            if not self._is_active:
                if self._check_conditions():
                    await self._activate_sector()
                else:
                    _LOGGER.debug("Triggered, but conditions for %s not met", self.name)
        else:
            if self._is_active and not self._off_timer_task:
                _LOGGER.debug("Starting off-delay timer (%ss) for %s", self._off_delay, self.name)
                self._off_timer_task = self.hass.async_create_task(self._async_off_delay())

    async def _async_off_delay(self):
        """Wait for delay and then restore."""
        try:
            await asyncio.sleep(self._off_delay)
            await self._deactivate_sector()
        except asyncio.CancelledError:
            _LOGGER.debug("Off-delay timer for %s was cancelled", self.name)
        finally:
            self._off_timer_task = None

    async def _handle_context_change(self, event):
        """Update lighting if context changes while active."""
        if self._is_active:
            new_state = event.data.get("new_state")
            if new_state:
                _LOGGER.info("Context changed to %s, updating scene for %s", new_state.state, self.name)
                await self._apply_context_scene()

    async def _activate_sector(self):
        """Store state and apply scene."""
        _LOGGER.info("Activating sector %s", self.name)
        
        # 1. Create Snapshot (only if we have targets)
        if self._targets:
            _LOGGER.debug("Creating snapshot %s for entities %s", self._snapshot_id, self._targets)
            try:
                await self.hass.services.async_call(
                    SCENE_DOMAIN,
                    "create",
                    {
                        "scene_id": self._snapshot_id,
                        "snapshot_entities": self._targets,
                    },
                )
            except Exception as err:
                _LOGGER.error("Failed to create snapshot for sector %s: %s", self.name, err)
                # We continue anyway, but restore will fail later
        else:
            _LOGGER.debug("No target entities for sector %s, skipping snapshot", self.name)
        
        self._is_active = True
        self.async_write_ha_state()
        
        # 2. Apply Scene
        await self._apply_context_scene()

    async def _apply_context_scene(self):
        """Determine and apply the correct scene from mapping."""
        if not self._context_mapping:
            _LOGGER.warning("No context mapping defined for sector %s", self.name)
            return

        context_state = "default"
        if self._context_entity:
            state = self.hass.states.get(self._context_entity)
            if state:
                context_state = state.state
        
        _LOGGER.debug("Determining scene for state '%s' in sector %s", context_state, self.name)
        
        # Mapping abfragen
        scene_entity = self._context_mapping.get(context_state)
        
        if not scene_entity:
            _LOGGER.debug("No specific scene for '%s', trying 'default'", context_state)
            scene_entity = self._context_mapping.get("default")

        if scene_entity:
            # Check if scene exists
            if self.hass.states.get(scene_entity):
                await self.hass.services.async_call(
                    SCENE_DOMAIN, "turn_on", {ATTR_ENTITY_ID: scene_entity}
                )
                _LOGGER.info("Applied scene %s for sector %s (context: %s)", scene_entity, self.name, context_state)
            else:
                _LOGGER.error("Scene %s does not exist! Cannot apply for sector %s", scene_entity, self.name)
        else:
            _LOGGER.warning("No scene mapped for state %s (and no default) in sector %s", context_state, self.name)

    async def _deactivate_sector(self):
        """Restore previous state."""
        _LOGGER.info("Deactivating sector %s, restoring snapshot", self.name)
        
        snapshot_entity = f"scene.{self._snapshot_id}"
        await self.hass.services.async_call(
            SCENE_DOMAIN, "turn_on", {ATTR_ENTITY_ID: snapshot_entity}
        )
        
        self._is_active = False
        self.async_write_ha_state()
