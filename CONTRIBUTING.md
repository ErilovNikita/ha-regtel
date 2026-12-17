# Разработка и выпуск

## Локальная проверка

В чистом окружении Python 3.14 из корня проекта выполните

```sh
python -m pip install homeassistant==2026.12.2 -r requirements.txt
python tests/smoke.py
python scripts/package.py
```

Тест использует временную конфигурацию Home Assistant и имитацию ответов провайдера.
Для проверки реального кабинета отдельно запустите `python check.py LOGIN` или
`python check.py LOGIN --last-payment-dates`. Введите пароль по запросу.
Логин сохраняется в истории команд, а вывод содержит данные договора. Не публикуйте их.

## Первый выпуск

- Включить Issues и Actions в публичном репозитории. Добавить описание и темы
  `home-assistant`, `custom-component`, `hacs`, `regtel`, `isp`.
- Сверить минимальную версию в hacs.json с результатом установки на этой версии.
- Обновить версию manifest.json и CHANGELOG.md. Проверить чистую установку
  и обновление поверх предыдущей версии на тестовом экземпляре.
- Дождаться успешных HACS, Hassfest и smoke для выпускаемого коммита.
- Скачать артефакт regtel-package, извлечь из него regtel.zip. Создать полный
  GitHub Release с тегом v<версия>, приложить внутренний regtel.zip для ручной установки.
  Marketplace устанавливает файлы из custom_components/regtel в исходниках релиза.
- Проверить ссылку установки в README. Подать [заявку в каталог](https://contributors.home-assistant.io/marketplace/guides/catalog/)
  через файл integration в hacs/default, указав ссылки на релиз и обе проверки.
