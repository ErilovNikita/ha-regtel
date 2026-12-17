# ha-regtel
> Home Assistant integration for tracking your RegionTelecom balance, payments and services.

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Latest Release](https://img.shields.io/github/v/release/ErilovNikita/ha-regtel?label=Latest%20Release)](https://github.com/ErilovNikita/ha-regtel/releases/latest)
[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/ErilovNikita/ha-regtel)
[![Validation](https://github.com/ErilovNikita/ha-regtel/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/ErilovNikita/ha-regtel/actions/workflows/validate.yml)

<p align="center" width="100%">
  <img src="custom_components/regtel/brand/logo.png" width="50%" alt="РегионТелеком" />
</p>

🇷🇺 [Русский](README.md) · 🇺🇸 **English**

Check your balance and see when your last payment went through from your Home Assistant dashboard. If your [RegionTelecom account](https://lk.regtel.ru/) has several contracts, each gets its own device.

> [!WARNING]
> This unofficial integration reads data from the RegionTelecom portal. Changes to the portal may affect the integration.

## Features
- Supported languages
  - 🇷🇺 Русский
  - 🇺🇸 English
- Multiple contracts and services under one login
- Shared updates for all sensors under one login
  - Automatically every 30 minutes
  - On demand with `homeassistant.update_entity`

## Sensors

| Sensor | Example | Scope |
| :--- | ---: | :--- |
| Balance | ₽850.50 | Per contract |
| Promised payment | ₽100 | Per contract |
| Last payment | 2026-11-03 | Per contract |
| Service status | Активна | Per service |
| Subscription fee | ₽500 | Per service |

Open the device to find the contract number under **Serial number** and the plan under **Model**. Speed appears when the plan name includes it. For multiple services, sensor names include the service login. Status values retain the provider’s original wording.

<!-- ha-marketplace:exclude-start -->

## Installation
### Automatic
> [!TIP]
> Recommended installation via Marketplace or HACS.

[![Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ErilovNikita&repository=ha-regtel&category=integration)
[![HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=ErilovNikita&repository=ha-regtel&category=integration)

On Home Assistant **2026.11 or later**, select the Marketplace button, confirm adding the repository if prompted, then install the integration. Restart Home Assistant.

**HACS** · Add `https://github.com/ErilovNikita/ha-regtel` as a custom repository of type Integration. Download “РегионТелеком” and restart Home Assistant.

### Manual
Copy the `custom_components/regtel` folder into your configuration directory. Verify that `config/custom_components/regtel/manifest.json` exists.

Restart Home Assistant after installation.

<!-- ha-marketplace:exclude-end -->

## Configuration
### Automatic
[![Start setup](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=regtel)

### Manual
1. Open **Settings → Devices & services → Add integration**.
2. Search for **РегионТелеком** and enter your provider account credentials.
3. Open the device for your contract and add its balance sensor to your dashboard.
4. 🎉 Done!

> [!TIP]
> **Automation idea** · Choose a numeric state trigger, select the balance sensor and set “Below” to 100. Add a phone notification to get a reminder when your balance crosses below ₽100.

## Troubleshooting

- **Sign-in failed?** Check your password and look for a CAPTCHA on the provider’s website.
- **Need a fresh balance?** Run `homeassistant.update_entity` on the balance sensor.
- **Missing payment date?** Unknown means the export contains no accepted payments. Unavailable means the integration could not read the history. If the entire portal is unreachable, all sensors become unavailable until the next successful refresh.

Home Assistant stores credentials in its configuration. Protect your backups and redact logins, contract numbers and payment details before sharing logs or screenshots.

[Changes and upgrade notes](CHANGELOG.md) · [Report an issue](https://github.com/ErilovNikita/ha-regtel/issues/new/choose) · [Development guide in Russian](CONTRIBUTING.md)

## License
This project is licensed under the [MIT License](LICENSE).
