"""Run with python tests/smoke.py in an environment with Home Assistant."""
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from homeassistant import bootstrap, loader
from homeassistant.core import HomeAssistant
from requests import Response
from homeassistant.helpers import device_registry as dr, entity_registry as er


def history(extra=""):
    response = Response()
    response.status_code = 200
    response._content = ("""Дата;Номер платежа;Договор;Состояние;Способ платежа;Сумма;Валюта
1 ноября 2026;001;12345;Принят;Банк;1 200,50;руб
1 ноября 2026;001;12345;Принят;Банк;1 200,50;руб
2 ноября 2026;002;12345;Отказ;Банк;200;руб
3 ноября 2026;003;67890;Принят;Карта;300;руб
""" + extra).encode()
    return response


def page(*args, **kwargs):
    if args and "payment/history" in args[0]:
        return history()
    response = Response()
    response.status_code = 200
    response._content = """
    <select name="contract"><option selected>12345</option></select>
    Баланс: −1 234,56 руб. Обещанный платеж: 100 руб. Оператор
    <table><tr><td>user1</td><td>Плюс 100 Мбит/с</td><td>500 руб</td>
    <td></td><td>Активна</td></tr></table>
    """.encode()
    return response


def two_contracts(url, **kwargs):
    if "payment/history" in url:
        return history()
    response = page()
    second = url.endswith("&agrmid=2")
    options = b'<option value="1">12345</option><option value="2">67890</option>'
    selected = b'2' if second else b'1'
    options = options.replace(selected + b'">', selected + b'" selected>')
    response._content = response.content.replace(b"<option selected>12345</option>", options)
    if second:
        response._content = response.content.replace("−1 234,56".encode(), b"42")
        response._content = response.content.replace(b"500", b"700")
    return response


async def run(directory):
    (Path(directory) / "custom_components").symlink_to(
        Path(__file__).resolve().parents[1] / "custom_components"
    )
    hass = HomeAssistant(directory)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    assert await bootstrap.async_from_config_dict({"homeassistant": {"time_zone": "Europe/Moscow"}}, hass)
    await hass.async_start()
    try:
        events = []
        hass.bus.async_listen("regtel_payment", lambda event: events.append(event.data))
        flow = hass.config_entries.flow
        form = await flow.async_init("regtel", context={"source": "user"})
        assert form["step_id"] == "user", form
        with patch("requests.Session.get", side_effect=page):
            result = await flow.async_configure(
                form["flow_id"], {"username": "test", "password": "test"}
            )
            await hass.async_block_till_done()
            entry = result["result"]
            states = [s for s in hass.states.async_all("sensor") if s.entity_id.startswith("sensor.regtel_")]
            print([(s.entity_id, s.state) for s in states])
            assert {s.state for s in states} >= {
                "-1234.56", "100", "500", "Активна"
            }
            assert len(states) == 5
            devices = dr.async_get(hass)
            device, = dr.async_entries_for_config_entry(devices, entry.entry_id)
            assert device.serial_number == "12345"
            assert device.manufacturer == "РегионТелеком"
            assert device.model == "Плюс • 100 Мбит/с", device.model
            assert not events
            last = next(s for s in states if s.entity_id.endswith("_last_payment"))
            assert last.state == "2026-11-01"
            assert last.attributes["device_class"] == "date"
            assert "unit_of_measurement" not in last.attributes
            assert not hass.states.async_all("calendar")
            def refreshed(url, **kwargs):
                if "payment/history" in url:
                    return history("4 ноября 2026;004;12345;Принят;Банк;350;руб")
                return page()
            with patch("requests.Session.get", side_effect=refreshed):
                for _ in range(2):
                    await entry.runtime_data.async_refresh()
                await hass.async_block_till_done()
            assert not events
            assert hass.states.get(last.entity_id).state == "2026-11-04"
            overview = page()
            overview._content += b'<a class="show-vgroups" url="/grid" id="agr-1" crf="token"></a>'
            grid = Response()
            grid.status_code = 200
            grid._content = b'{"body":[[{"login":"user1"},"Basic","450",null,{"state":"OK"}]]}'
            with patch("requests.Session.get", return_value=overview), patch(
                "requests.Session.post", return_value=grid
            ):
                await entry.runtime_data.async_refresh()
            assert hass.states.get(last.entity_id).state == "unavailable"
            updated = {s.state for s in hass.states.async_all("sensor")}
            assert devices.async_get(device.id).model == "Basic"
            assert {"450", "OK"} <= updated, updated
            assert await hass.config_entries.async_unload(entry.entry_id)
            assert all(s.state == "unavailable" for s in hass.states.async_all("sensor") if s.entity_id.startswith("sensor.regtel_"))
            devices = dr.async_get(hass)
            entities = er.async_get(hass)
            legacy = devices.async_get_or_create(
                config_entry_id=entry.entry_id,
                identifiers={("regtel", f"{entry.entry_id}:12345:user1")},
            )
            for state in states[3:]:
                entities.async_update_entity(state.entity_id, device_id=legacy.id)
            with patch("requests.Session.get", side_effect=two_contracts):
                assert await hass.config_entries.async_setup(entry.entry_id)
                await hass.async_block_till_done()
            registered = dr.async_entries_for_config_entry(devices, entry.entry_id)
            assert len(registered) == 2, registered
            assert devices.async_get(legacy.id) is None
            for device in registered:
                items = er.async_entries_for_device(entities, device.id)
                assert len(items) == 5, items
                items = [item for item in items if item.entity_id.startswith("sensor.")]
                values = {hass.states.get(item.entity_id).state for item in items}
                if device.serial_number == "12345":
                    assert {"500", "-1234.56"} <= values
                    assert {item.entity_id for item in items} == {s.entity_id for s in states}
                else:
                    assert device.serial_number == "67890"
                    assert {"700", "42", "2026-11-03"} <= values
    finally:
        await hass.async_stop()


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        asyncio.run(run(directory))
