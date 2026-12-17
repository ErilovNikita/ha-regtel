"""Validate credentials before adding or reauthenticating a login."""
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .regtel import CabinetError, LoginError, RegtelClient


def _validate(login, password):
    with RegtelClient(login, password) as client:
        client.get_overview()


class RegtelFlow(ConfigFlow, domain="regtel"):
    async def async_step_user(self, user_input=None):
        return await self._credentials("user", user_input)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._credentials("reauth_confirm", user_input)

    async def _credentials(self, step, data):
        entry = self._get_reauth_entry() if step == "reauth_confirm" else None
        errors = {}
        if data is not None:
            login = entry.data[CONF_USERNAME] if entry else data[CONF_USERNAME].strip()
            await self.async_set_unique_id(login)
            if not entry:
                self._abort_if_unique_id_configured()
            try:
                await self.hass.async_add_executor_job(_validate, login, data[CONF_PASSWORD])
            except LoginError:
                errors["base"] = "invalid_auth"
            except CabinetError:
                errors["base"] = "cannot_connect"
            else:
                if entry:
                    return self.async_update_reload_and_abort(entry, data_updates=data)
                return self.async_create_entry(title=login, data={**data, CONF_USERNAME: login})

        fields = {}
        if not entry:
            fields[vol.Required(CONF_USERNAME)] = vol.All(str, vol.Strip, vol.Length(min=1))
        fields[vol.Required(CONF_PASSWORD)] = TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
        return self.async_show_form(step_id=step, data_schema=vol.Schema(fields), errors=errors)
