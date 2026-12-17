"""Config flow for the IR Candles integration."""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.components.infrared import (
    DOMAIN as INFRARED_DOMAIN,
)
from homeassistant.components.infrared import (
    async_get_emitters,
    async_get_receivers,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_INFRARED_ENTITY_ID,
    CONF_INFRARED_RECEIVER_ENTITY_ID,
    CONF_REMOTE_MODEL,
    DOMAIN,
    REMOTES,
)


class IRCandlesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for IR Candles."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        emitter_entity_ids = async_get_emitters(self.hass)
        if not emitter_entity_ids:
            return self.async_abort(reason="no_emitters")
        receiver_entity_ids = async_get_receivers(self.hass)

        if user_input is not None:
            entity_id = user_input[CONF_INFRARED_ENTITY_ID]
            remote_model = user_input[CONF_REMOTE_MODEL]

            await self.async_set_unique_id(f"ir_candles_{entity_id}_{remote_model}")
            self._abort_if_unique_id_configured()

            ent_reg = er.async_get(self.hass)
            entry = ent_reg.async_get(entity_id)
            entity_name = (
                entry.name or entry.original_name or entity_id if entry else entity_id
            )
            title = f"IR Candles with {REMOTES[remote_model]['name']} via {entity_name}"

            return self.async_create_entry(title=title, data=user_input)

        remotes_list = list(REMOTES.keys())
        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_REMOTE_MODEL): SelectSelector(
                        SelectSelectorConfig(
                            options=remotes_list,
                            translation_key="remote_model",
                            mode=SelectSelectorMode.DROPDOWN,
                            sort=True,
                        )
                    ),
                    probatio.Required(CONF_INFRARED_ENTITY_ID): EntitySelector(
                        EntitySelectorConfig(
                            domain=INFRARED_DOMAIN,
                            include_entities=emitter_entity_ids,
                        )
                    ),
                    probatio.Optional(CONF_INFRARED_RECEIVER_ENTITY_ID): EntitySelector(
                        EntitySelectorConfig(
                            domain=INFRARED_DOMAIN,
                            include_entities=receiver_entity_ids,
                        )
                    ),
                }
            ),
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfigure flow."""
        errors: dict[str, str] = {}

        entry = self._get_reconfigure_entry()

        emitter_entity_ids = async_get_emitters(self.hass)
        receiver_entity_ids = async_get_receivers(self.hass)
        if not emitter_entity_ids and not receiver_entity_ids:
            return self.async_abort(reason="no_infrared_entities")

        if user_input is not None:
            emitter_id = user_input.get(CONF_INFRARED_ENTITY_ID)
            receiver_id = user_input.get(CONF_INFRARED_RECEIVER_ENTITY_ID)
            if emitter_id or receiver_id:
                if emitter_id:
                    self._async_abort_entries_match(
                        {
                            CONF_REMOTE_MODEL: entry.data[CONF_REMOTE_MODEL],
                            CONF_INFRARED_ENTITY_ID: emitter_id,
                        }
                    )
                if receiver_id:
                    self._async_abort_entries_match(
                        {
                            CONF_REMOTE_MODEL: entry.data[CONF_REMOTE_MODEL],
                            CONF_INFRARED_RECEIVER_ENTITY_ID: receiver_id,
                        }
                    )
                return self.async_update_reload_and_abort(
                    entry,
                    data={
                        CONF_REMOTE_MODEL: entry.data[CONF_REMOTE_MODEL],
                        **user_input,
                    },
                )

            errors["base"] = "missing_infrared_entity"

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema(
                    {
                        probatio.Optional(CONF_INFRARED_ENTITY_ID): EntitySelector(
                            EntitySelectorConfig(
                                domain=INFRARED_DOMAIN,
                                include_entities=emitter_entity_ids,
                            )
                        ),
                        probatio.Optional(
                            CONF_INFRARED_RECEIVER_ENTITY_ID
                        ): EntitySelector(
                            EntitySelectorConfig(
                                domain=INFRARED_DOMAIN,
                                include_entities=receiver_entity_ids,
                            )
                        ),
                    }
                ),
                entry.data,
            ),
            errors=errors,
        )
