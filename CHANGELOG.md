# История изменений / Changelog

## 0.5.0

Номер договора теперь указан в серийном номере устройства. Тариф и скорость
отображаются в модели. Обновите карточки и автоматизации, использующие удалённые
датчики договора, тарифа и скорости.

The contract number is now the device serial number. The model lists the plan
and speed. Update dashboards and automations that used the retired contract,
plan or speed sensors.

## 0.4.0

«Последний платёж» хранит дату последнего принятого пополнения. Идентификатор
сохранён. Календарь и событие `regtel_payment` удалены.

Last payment now reports the date of the most recent accepted payment under
the same entity ID. The calendar and `regtel_payment` event were removed.
