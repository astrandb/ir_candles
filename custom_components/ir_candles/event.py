"""Event platform for IR Candles integration."""

import logging
from typing import override

from homeassistant.components.event import EventEntity
from homeassistant.components.infrared import (
    InfraredReceivedSignal,
    InfraredReceiverConsumerEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from infrared_protocols.commands.nec import NECCommand

from .const import CONF_INFRARED_RECEIVER_ENTITY_ID, CONF_REMOTE_MODEL, REMOTES
from .entity import IRCandlesEntity

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up IR Candles event entity from config entry."""
    if not (receiver_entity_id := entry.data.get(CONF_INFRARED_RECEIVER_ENTITY_ID)):
        return
    async_add_entities(
        [LEDIrEventEntity(entry, entry.data[CONF_REMOTE_MODEL], receiver_entity_id)]
    )


class LEDIrEventEntity(IRCandlesEntity, InfraredReceiverConsumerEntity, EventEntity):
    """Event entity that fires when an IR Candles command is received."""

    _attr_translation_key = "received_command"

    def __init__(
        self, entry: ConfigEntry, device_type: str, receiver_entity_id: str
    ) -> None:
        """Initialize the event entity."""
        super().__init__(entry, device_type, unique_id_suffix="receiver")
        self._infrared_receiver_entity_id = receiver_entity_id
        self.remote_model = device_type
        self.ir_address = REMOTES[self.remote_model]["address"]
        self._attr_event_types = [
            *list(REMOTES[self.remote_model]["buttons"]),
            "on",
            "off",
        ]

    @callback
    @override
    def _handle_signal(self, signal: InfraredReceivedSignal) -> bool:
        """Handle a received IR signal."""
        command_received = NECCommand.from_raw_timings(signal.timings)
        if command_received is None:
            return False

        _LOGGER.debug(
            "Received IR command:  0x%02X  address: 0x%04X",
            command_received.command,
            command_received.address,
        )

        if command_received.address != self.ir_address:
            return False

        all_events: dict[str, int] = {
            **REMOTES[self.remote_model]["buttons"],
            "on": REMOTES[self.remote_model]["light"]["on"],
            "off": REMOTES[self.remote_model]["light"]["off"],
        }

        event_type: str | None = next(
            (k for k, v in all_events.items() if v == command_received.command),
            None,
        )
        if event_type is None:
            return False

        _LOGGER.debug(
            "Decoded IR command: %s (0x%02X)", event_type, command_received.command
        )

        self._trigger_event(event_type)
        async_dispatcher_send(self.hass, self.entry.entry_id, event_type)
        self.async_write_ha_state()
        return True
