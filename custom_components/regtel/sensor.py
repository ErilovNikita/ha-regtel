"""Contract totals and per-service sensors."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

MONEY = {"device_class": SensorDeviceClass.MONETARY, "native_unit_of_measurement": "RUB"}
CONTRACT = (
    SensorEntityDescription(key="last_payment", translation_key="last_payment", device_class=SensorDeviceClass.DATE),
    SensorEntityDescription(key="balance_rub", translation_key="balance", **MONEY),
    SensorEntityDescription(key="promised_payment_rub", translation_key="payment", **MONEY),
)
SERVICE = (
    SensorEntityDescription(key="status", translation_key="status", icon="mdi:information"),
    SensorEntityDescription(key="fee_rub", translation_key="fee", **MONEY),
)


def _model(overview):
    plans = []
    for item in overview.accounts:
        parts = [item.tariff] if item.tariff else []
        if item.speed_mbps is not None:
            parts.append(f"{item.speed_mbps} Мбит/с")
        if parts:
            label = " • ".join(parts)
            if len(overview.accounts) > 1:
                label = f"{item.account} — {label}"
            plans.append(label)
    return " / ".join(plans) or None


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    known = set()
    devices = dr.async_get(hass)
    entities = er.async_get(hass)

    def merge_service_devices(base, target, registered):
        # v0.1 used a separate device for each service. Keep entity IDs intact.
        for device in registered:
            if not any(domain == "regtel" and key.startswith(base + ":")
                       for domain, key in device.identifiers):
                continue
            for item in er.async_entries_for_device(entities, device.id, include_disabled_entities=True):
                if item.config_entry_id == entry.entry_id:
                    entities.async_update_entity(item.entity_id, device_id=target.id)
            devices.async_update_device(device.id, remove_config_entry_id=entry.entry_id)


    @callback
    def discover():
        if not coordinator.last_update_success:
            return
        new = []
        registered = dr.async_entries_for_config_entry(devices, entry.entry_id)
        for contract, overview in coordinator.data.items():
            base = f"{entry.entry_id}:{contract}"
            identifier = ("regtel", base)
            model = _model(overview)
            info = DeviceInfo(
                identifiers={identifier},
                name=f"Regtel {contract}",
                manufacturer="РегионТелеком",
                serial_number=contract,
                model=model,
                configuration_url="https://lk.regtel.ru/",
            )
            target = next((d for d in registered if identifier in d.identifiers), None)
            if target is not None:
                if (contract, None) not in known:
                    merge_service_devices(base, target, registered)
                if target.model != model:
                    devices.async_update_device(target.id, model=model)
            for account in [None, *(item.account for item in overview.accounts)]:
                identity = (contract, account)
                if identity in known:
                    continue
                known.add(identity)
                for description in CONTRACT if account is None else SERVICE:
                    new.append(RegtelSensor(coordinator, description, *identity, info))
        if new:
            async_add_entities(new)

    entry.async_on_unload(coordinator.async_add_listener(discover))
    discover()


class RegtelSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, description, contract, account, info):
        super().__init__(coordinator)
        self.entity_description = description
        self._contract = contract
        self._account = account
        base = f"{coordinator.config_entry.entry_id}:{contract}"
        service = f":{account}" if account is not None else ""
        self._attr_unique_id = f"{base}{service}:{description.key}"
        self._attr_device_info = info

    @property
    def name(self):
        name = super().name
        overview = self.coordinator.data.get(self._contract)
        if self._account and overview and len(overview.accounts) > 1:
            return f"{name} · {self._account}"
        return name

    @property
    def _source(self):
        overview = self.coordinator.data.get(self._contract)
        if overview is None:
            return None
        if self._account is None:
            return overview
        return next((a for a in overview.accounts if a.account == self._account), None)

    @property
    def available(self):
        if self.entity_description.key == "last_payment" and self.coordinator.last_payment_dates is None:
            return False
        return super().available and self._source is not None

    @property
    def native_value(self):
        if self.entity_description.key == "last_payment":
            return (self.coordinator.last_payment_dates or {}).get(self._contract)
        return getattr(self._source, self.entity_description.key, None)
