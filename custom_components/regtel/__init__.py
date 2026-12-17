"""РегионТелеком. Keep the standalone client importable without Home Assistant."""


async def async_setup_entry(hass, entry):
    from homeassistant.helpers import entity_registry as er
    from .coordinator import RegtelCoordinator

    # Remove retired calendars and sensors now represented by device metadata.
    registry = er.async_get(hass)
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if item.platform != "regtel":
            continue
        if (item.domain == "calendar" and item.unique_id.endswith(":payments")) or (
            item.domain == "sensor"
            and item.unique_id.endswith((":selected_contract", ":tariff", ":speed_mbps"))
        ):
            registry.async_remove(item.entity_id)

    coordinator = RegtelCoordinator(hass, entry)
    entry.async_on_unload(coordinator.client.close)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, ["sensor"])
