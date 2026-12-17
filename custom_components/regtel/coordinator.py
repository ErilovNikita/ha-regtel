"""Shared cabinet session for all sensors of one login."""
from datetime import timedelta
import logging

from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .regtel import CabinetError, LoginError, Overview, RegtelClient


class RegtelCoordinator(DataUpdateCoordinator[dict[str, Overview]]):
    def __init__(self, hass, entry):
        super().__init__(
            hass, logging.getLogger(__name__), name="regtel", config_entry=entry,
            update_interval=timedelta(minutes=30),
        )
        self.client = RegtelClient(entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])

        self.last_payment_dates = None

    def _fetch(self):
        contracts = self.client.get_contracts()
        try:
            dates = self.client.get_last_payment_dates()
        except CabinetError as err:
            logging.getLogger(__name__).warning("Regtel: %s", err)
            return contracts, None
        return contracts, dates

    async def _async_update_data(self):
        try:
            contracts, self.last_payment_dates = await self.hass.async_add_executor_job(self._fetch)
        except LoginError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except CabinetError as err:
            raise UpdateFailed(str(err)) from err

        return contracts
