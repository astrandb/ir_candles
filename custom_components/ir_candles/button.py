"""Button platform for the IR Candle integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    CONF_INFRARED_ENTITY_ID,
    CONF_REMOTE_MODEL,
    REMOTES,
    IRCandlesCode,
)
from .entity import IRCandlesEntity

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class IRCandlesButtonDescription(ButtonEntityDescription):
    """Describes an IR Candles button."""

    command_code: IRCandlesCode
    dimmable: bool = False


BUTTON_DESCRIPTIONS: tuple[IRCandlesButtonDescription, ...] = (
    IRCandlesButtonDescription(
        key="brightness_up",
        translation_key="brightness_up",
        icon="mdi:brightness-7",
        command_code=IRCandlesCode.BRIGHTNESS_UP,
        dimmable=True,
    ),
    IRCandlesButtonDescription(
        key="brightness_down",
        translation_key="brightness_down",
        icon="mdi:brightness-5",
        command_code=IRCandlesCode.BRIGHTNESS_DOWN,
        dimmable=True,
    ),
    IRCandlesButtonDescription(
        key="flickering",
        translation_key="flickering",
        icon="mdi:lightbulb-on-outline",
        command_code=IRCandlesCode.FLICKERING,
    ),
    IRCandlesButtonDescription(
        key="flickering_10",
        translation_key="flickering",
        icon="mdi:lightbulb-on-outline",
        command_code=IRCandlesCode.FLICKERING_10,
    ),
    IRCandlesButtonDescription(
        key="steady",
        translation_key="steady",
        icon="mdi:lightbulb-outline",
        command_code=IRCandlesCode.STEADY,
    ),
    IRCandlesButtonDescription(
        key="steady_10",
        translation_key="steady",
        icon="mdi:lightbulb-outline",
        command_code=IRCandlesCode.STEADY_10,
    ),
    IRCandlesButtonDescription(
        key="timer_2h",
        translation_key="timer_2h",
        icon="mdi:timer-outline",
        command_code=IRCandlesCode.TIMER_2H,
    ),
    IRCandlesButtonDescription(
        key="timer_4h",
        translation_key="timer_4h",
        icon="mdi:timer-outline",
        command_code=IRCandlesCode.TIMER_4H,
    ),
    IRCandlesButtonDescription(
        key="timer_4h_10",
        translation_key="timer_4h",
        icon="mdi:timer-outline",
        command_code=IRCandlesCode.TIMER_4H_10,
    ),
    IRCandlesButtonDescription(
        key="timer_6h",
        translation_key="timer_6h",
        icon="mdi:timer-outline",
        command_code=IRCandlesCode.TIMER_6H,
    ),
    IRCandlesButtonDescription(
        key="timer_8h",
        translation_key="timer_8h",
        icon="mdi:timer-outline",
        command_code=IRCandlesCode.TIMER_8H,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up IR Candles buttons from a config entry."""
    infrared_entity_id = entry.data[CONF_INFRARED_ENTITY_ID]
    async_add_entities(
        IRCandlesButton(entry, infrared_entity_id, description)
        for description in BUTTON_DESCRIPTIONS
        if any(
            description.key in button
            for button in REMOTES[entry.data[CONF_REMOTE_MODEL]]["buttons"]
        )
        and (
            (
                REMOTES[entry.data[CONF_REMOTE_MODEL]]["dimmable"]
                and description.dimmable
            )
            or (not description.dimmable)
        )
    )


class IRCandlesButton(IRCandlesEntity, ButtonEntity):
    """IR Candles button entity."""

    entity_description: IRCandlesButtonDescription

    def __init__(
        self,
        entry: ConfigEntry,
        infrared_entity_id: str,
        description: IRCandlesButtonDescription,
    ) -> None:
        """Initialize the button entity."""
        super().__init__(entry, infrared_entity_id, unique_id_suffix=description.key)
        self.entity_description = description
        self.remote_model = entry.data[CONF_REMOTE_MODEL]

    async def async_press(self) -> None:
        """Send the IR command for this button."""
        await self._send_command(
            REMOTES[self.remote_model]["buttons"][self.entity_description.key]
        )
