# ha-regtel
> Баланс, платежи и услуги РегионТелеком в Home Assistant.

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Latest Release](https://img.shields.io/github/v/release/ErilovNikita/ha-regtel?label=Latest%20Release)](https://github.com/ErilovNikita/ha-regtel/releases/latest)
[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/ErilovNikita/ha-regtel)
[![Validation](https://github.com/ErilovNikita/ha-regtel/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/ErilovNikita/ha-regtel/actions/workflows/validate.yml)

<p align="center" width="100%">
  <img src="custom_components/regtel/brand/logo.png" width="50%" alt="РегионТелеком" />
</p>

🇷🇺 **Русский** · 🇺🇸 [English](README.en.md)

Узнайте, сколько осталось на счёте и когда прошёл последний платёж, прямо на панели Home Assistant. Если в [личном кабинете](https://lk.regtel.ru/) несколько договоров, у каждого будет своё устройство.

> [!WARNING]
> Это неофициальная интеграция. Она только читает данные и зависит от структуры страниц личного кабинета РегионТелеком.

## Возможности
- Поддержка двух языков
  - 🇷🇺 Русский
  - 🇺🇸 English
- Несколько договоров и услуг в одном личном кабинете
- Обновление всех датчиков одного логина
  - Автоматически каждые 30 минут
  - Вручную через `homeassistant.update_entity`

## Датчики

| Датчик | Пример | Где появится |
| :--- | ---: | :--- |
| Баланс | 850,50 ₽ | На каждом договоре |
| Обещанный платёж | 100 ₽ | На каждом договоре |
| Последний платёж | 2026-11-03 | На каждом договоре |
| Статус услуги | Активна | Для каждой услуги |
| Абонентская плата | 500 ₽ | Для каждой услуги |

Номер договора указан в поле **Серийный номер**, тариф и скорость — в поле **Модель**. Скорость берётся из названия тарифа. Если услуг несколько, рядом с названием датчика появится логин услуги.

<!-- ha-marketplace:exclude-start -->

## Установка
### Автоматически
> [!TIP]
> Рекомендуемый способ установки через Marketplace или HACS.

[![Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ErilovNikita&repository=ha-regtel&category=integration)
[![HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=ErilovNikita&repository=ha-regtel&category=integration)

В Home Assistant **2026.11 и новее** нажмите кнопку Marketplace, подтвердите добавление репозитория, если появится запрос, и установите интеграцию. Перезапустите Home Assistant.

**HACS** · Добавьте `https://github.com/ErilovNikita/ha-regtel` в пользовательские репозитории с типом «Интеграция». Скачайте «РегионТелеком» и перезапустите Home Assistant.

### Вручную
Скопируйте папку `custom_components/regtel` в каталог конфигурации. Проверьте путь `config/custom_components/regtel/manifest.json`.

После установки перезапустите Home Assistant.

<!-- ha-marketplace:exclude-end -->

## Конфигурация
### Автоматически
[![Start setup](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=regtel)

### Вручную
1. Откройте **Настройки → Устройства и службы → Добавить интеграцию**.
2. Найдите **РегионТелеком** и введите логин и пароль личного кабинета.
3. Откройте устройство нужного договора и добавьте датчик баланса на панель.
4. 🎉 Готово!

> [!TIP]
> **Идея для автоматизации** · Выберите триггер «Числовое состояние», датчик баланса и порог «Ниже 100». Добавьте уведомление на телефон. Оно придёт, когда баланс пересечёт порог сверху вниз.

## Если данные не обновляются

- **Не получается войти?** Проверьте пароль и наличие капчи на сайте провайдера.
- **Нужно обновить баланс сейчас?** Выполните действие `homeassistant.update_entity` для датчика баланса.
- **Нет даты платежа?** «Неизвестно» означает, что в выгрузке нет принятых пополнений. «Недоступно» означает, что историю загрузить не удалось. При сбое всего кабинета недоступны все датчики до следующего успешного опроса.

Home Assistant сохраняет учётные данные в конфигурации. Защитите резервные копии. Перед публикацией логов и снимков экрана скройте логины, номера договоров и данные платежей.

[Изменения и переход на 0.5.0](CHANGELOG.md) · [Сообщить об ошибке](https://github.com/ErilovNikita/ha-regtel/issues/new/choose) · [Разработка](CONTRIBUTING.md)

## License
Проект распространяется на условиях лицензии [MIT](LICENSE).
