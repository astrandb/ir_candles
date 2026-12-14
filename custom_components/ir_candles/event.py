"""Event entity for the IR Candles integration."""

import logging
from enum import IntEnum

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.components.infrared import (
    InfraredReceivedSignal,
    InfraredReceiverConsumerEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from infrared_protocols.commands.nec import NECCommand

from .const import CONF_INFRARED_RECEIVER_ENTITY_ID, REMOTES

_LOGGER = logging.getLogger(__name__)

MY_IR_ADDRESS = 0xFF00


class IrCommand(IntEnum):
    """IR command codes for the remote control."""

    OFF = 0x02
    ON = 0x00
    TIMER_4H = 0x08
    TIMER_8H = 0x0A
    FLICKERING = 0x10
    STEADY = 0x12


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up IR Candles event entity from config entry."""
    if not (receiver_entity_id := entry.data.get(CONF_INFRARED_RECEIVER_ENTITY_ID)):
        return
    async_add_entities([IrReceivedCommandEvent(entry, receiver_entity_id)])


class IrReceivedCommandEvent(InfraredReceiverConsumerEntity, EventEntity):
    """Fire an event when a button on the IR Candles remote is pressed."""

    _attr_has_entity_name = True
    _attr_translation_key = "received_command"
    _attr_device_class = EventDeviceClass.BUTTON

    def __init__(self, entry: ConfigEntry, receiver_entity_id: str) -> None:
        """Initialize the event entity."""
        self.config_entry = entry
        self._attr_unique_id = f"{entry.entry_id}_remote"
        self._attr_event_types = [
            *list(REMOTES[self.config_entry.data["remote_model"]]["buttons"]),
            "on",
            "off",
        ]
        self._infrared_receiver_entity_id = receiver_entity_id
        self.ir_address = REMOTES[self.config_entry.data["remote_model"]]["address"]

    @callback
    def _handle_signal(self, signal: InfraredReceivedSignal) -> bool:
        """Handle a received IR signal."""
        command = NECCommand.from_raw_timings(signal.timings)
        if command is None:
            _LOGGER.debug("Failed to decode IR command")
            return False
        _LOGGER.debug(
            "Decoded IR command: address=%s command=%s",
            command.address,
            command.command,
        )
        if command.address != self.ir_address:
            return False

        try:
            event_type = IrCommand(command.command).name.lower()
        except ValueError:
            _LOGGER.debug("Unknown IR command: %s", command.command)
            return False

        self._trigger_event(
            event_type=event_type,
            event_attributes={"address": command.address, "command": command.command},
        )
        self.async_write_ha_state()
        return True
