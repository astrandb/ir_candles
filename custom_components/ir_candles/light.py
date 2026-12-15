"""Light platform for the IR Candles integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    EFFECT_OFF,
    ColorMode,
    LightEntity,
    LightEntityFeature,
    LightServiceArgument,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_INFRARED_ENTITY_ID, CONF_REMOTE_MODEL, REMOTES, IRCandlesCode
from .entity import IRCandlesEntity

PARALLEL_UPDATES = 1

_BRIGHTNESS_STEP = 50  # ~20% of 255


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up IR Candles light from a config entry."""
    async_add_entities(
        [IRCandlesDim(entry, entry.data[CONF_INFRARED_ENTITY_ID])]
    ) if REMOTES[entry.data[CONF_REMOTE_MODEL]]["dimmable"] else async_add_entities(
        [IRCandlesLight(entry, entry.data[CONF_INFRARED_ENTITY_ID])]
    )


class IRCandlesLight(IRCandlesEntity, LightEntity, RestoreEntity):
    """IR Candles candle — base entity for light."""

    _attr_assumed_state = True
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_translation_key = "candle"
    _attr_name = None

    def __init__(self, entry: ConfigEntry, infrared_entity_id: str) -> None:
        """Initialize the light entity."""
        super().__init__(entry, infrared_entity_id, unique_id_suffix="light")
        self._attr_color_mode = ColorMode.ONOFF
        self._attr_supported_color_modes = {ColorMode.ONOFF}
        self._attr_effect_list: list[str] = ["flickering", "steady"]
        self._attr_effect = EFFECT_OFF
        self._attr_is_on = False

    async def async_added_to_hass(self) -> None:
        """Restore last known state on startup."""
        await super().async_added_to_hass()
        if (state := await self.async_get_last_state()) is not None:
            self._attr_is_on = state.state == STATE_ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on brightness."""
        await self._send_command(IRCandlesCode.ON)
        self._attr_is_on = True
        effect: str | None = kwargs.get(LightServiceArgument.EFFECT)
        if effect and effect in self._attr_effect_list:
            await self._send_command(REMOTES[self.remote_model]["light"][effect])
            self._attr_effect = effect
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the candle."""
        await self._send_command(IRCandlesCode.OFF)
        self._attr_is_on = False
        self.async_write_ha_state()


class IRCandlesDim(IRCandlesLight):
    """IR Candles - dimmable light entity."""

    def __init__(self, entry: ConfigEntry, infrared_entity_id: str) -> None:
        """Initialize the light entity."""
        super().__init__(entry, infrared_entity_id)
        self._attr_color_mode = ColorMode.BRIGHTNESS
        self._attr_is_on = False
        self._attr_brightness: int = 255
        self._attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    async def async_added_to_hass(self) -> None:
        """Restore last known state on startup."""
        await super().async_added_to_hass()
        if (state := await self.async_get_last_state()) is not None:
            self._attr_is_on = state.state == STATE_ON
            if (
                brightness := state.attributes.get(LightServiceArgument.BRIGHTNESS)
            ) is not None:
                self._attr_brightness = int(brightness)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on or adjust brightness."""
        if LightServiceArgument.BRIGHTNESS_STEP_PCT in kwargs:
            step_pct: float = kwargs[LightServiceArgument.BRIGHTNESS_STEP_PCT]
            if step_pct > 0:
                await self._send_command(IRCandlesCode.BRIGHTNESS_UP)
                self._attr_brightness = min(
                    255, (self._attr_brightness or 128) + _BRIGHTNESS_STEP
                )
            else:
                await self._send_command(IRCandlesCode.BRIGHTNESS_DOWN)
                self._attr_brightness = max(
                    1, (self._attr_brightness or 128) - _BRIGHTNESS_STEP
                )
        else:
            await self._send_command(IRCandlesCode.ON)

        effect: str | None = kwargs.get(LightServiceArgument.EFFECT)
        if effect and effect in self._attr_effect_list:
            await self._send_command(REMOTES[self.remote_model]["light"][effect])
            self._attr_effect = effect

        self._attr_is_on = True
        self.async_write_ha_state()
