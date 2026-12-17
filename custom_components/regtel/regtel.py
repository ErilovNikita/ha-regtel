"""Read-only client for lk.regtel.ru. Python 3.10+."""
import csv
from datetime import date, datetime, timedelta
from io import StringIO
from zoneinfo import ZoneInfo
from dataclasses import dataclass
from urllib.parse import urljoin
import re
from decimal import Decimal

import requests
from bs4 import BeautifulSoup

BASE = "https://lk.regtel.ru/api.php?r="
ACCOUNT = BASE + "account/index"
LOGIN = BASE + "site/login"


class CabinetError(Exception):
    pass


class LoginError(CabinetError):
    pass


_MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()


def _last_payment_dates(content: bytes) -> dict[str, date]:
    latest = {}
    try:
        rows = csv.DictReader(StringIO(content.decode("utf-8-sig")), delimiter=";", strict=True)
        fields = {"Дата", "Договор", "Состояние", "Сумма"}
        if not fields.issubset(rows.fieldnames or []):
            raise CabinetError("Неизвестный формат таблицы платежей")
        for row in rows:
            if any(row[key] is None for key in fields):
                raise CabinetError("Неполная строка таблицы платежей")
            if row["Состояние"].strip().casefold() != "принят" or _parse_number(row["Сумма"]) <= 0:
                continue
            contract = row["Договор"].strip()
            day, month, year = row["Дата"].lower().split()
            paid_on = date(int(year), _MONTHS.index(month) + 1, int(day))
            latest[contract] = max(latest.get(contract, date.min), paid_on)
    except (ValueError, csv.Error) as err:
        raise CabinetError("Ошибка чтения даты платежа") from err
    return latest


@dataclass(frozen=True)
class Account:
    """Услуга и параметры тарифа."""

    account: str
    tariff: str
    status: str
    fee_rub: Decimal
    speed_mbps: Decimal | None


@dataclass(frozen=True)
class Overview:
    """Все номера договоров и данные выбранного договора."""

    contracts: tuple[str, ...]
    selected_contract: str
    balance_rub: Decimal
    promised_payment_rub: Decimal
    accounts: tuple[Account, ...]


def _clean(text: str) -> str:
    return " ".join(text.split())


def _parse_number(text: str) -> Decimal:
    match = re.search(r"[+−-]?\s*\d+(?:\s\d{3})*(?:[.,]\d+)?", _clean(text))
    if not match:
        raise CabinetError("Не удалось прочитать число")
    return Decimal(match[0].replace(" ", "").replace(",", ".").replace("−", "-"))


def _login_data(page: BeautifulSoup, login: str, password: str) -> dict[str, str]:
    token = page.select_one('form input[name="YII_CSRF_TOKEN"]')
    if not token or not token.get("value"):
        raise LoginError("Не найден токен формы входа")
    return {"LoginForm[login]": login, "LoginForm[password]": password,
            "YII_CSRF_TOKEN": token["value"], "yt0": "Войти"}


def _contract_options(page: BeautifulSoup):
    for tag in page.select("script, style, [hidden], .modal, .popbox"):
        tag.decompose()
    select = page.select_one("select#locationsList") or next((s for s in page.select("select") if
                   re.search("agrm|agreement|contract|dogovor", str(s.attrs), re.I)), None)
    if select is None:
        select = next((s for s in page.select("select")
                       if any(re.fullmatch(r"\d{5,}", _clean(o.text)) for o in s.select("option"))), None)
    if select is None:
        raise CabinetError("Не найден список договоров")
    options = [o for o in select.select("option") if _clean(o.text) and o.get("value") != ""]
    if not options:
        raise CabinetError("Пустой список договоров")
    return options


def _parse_overview(page: BeautifulSoup, accounts: tuple[Account, ...] | None = None) -> Overview:
    options = _contract_options(page)
    text = _clean(page.get_text(" ", strip=True))
    current = next((o for o in options if o.has_attr("selected")), options[0])
    balance = re.search(r"Баланс\s*:(.*?)Обещанный плат[её]ж\s*:(.*?)Оператор", text, re.I)
    if not balance:
        raise CabinetError("Изменился формат блока баланса")
    return Overview(
        contracts=tuple(_clean(option.text) for option in options),
        selected_contract=_clean(current.text),
        balance_rub=_parse_number(balance[1]),
        promised_payment_rub=_parse_number(balance[2]),
        accounts=_parse_accounts(page) if accounts is None else accounts,
    )


def _cell_text(value: object) -> str:
    if value is None:
        return ""
    return _clean(BeautifulSoup(str(value), "html.parser").get_text(" ", strip=True))


def _grid_accounts(grid: dict) -> tuple[Account, ...]:
    """Повторяет порядок колонок из App.Grid.row и обработку login/state."""
    if not isinstance(grid, dict):
        raise CabinetError("Ожидался объект JSON с таблицей услуг")
    if grid.get("unauthorized"):
        raise LoginError("Сессия истекла при загрузке услуг")
    rows = grid.get("body")
    if not isinstance(rows, list):
        raise CabinetError("В ответе кабинета отсутствует список услуг body")
    accounts = []
    for row in rows:
        if isinstance(row, dict):
            cells = list(row.values())
        elif isinstance(row, list):
            cells = row
        else:
            raise CabinetError("Неизвестный формат строки услуг")
        if len(cells) < 5:
            raise CabinetError("В таблице услуг меньше пяти колонок")
        login, tariff, fee, _, status = cells[:5]
        if isinstance(login, dict):
            login = login.get("login")
        if isinstance(status, dict):
            status = status.get("state")
        if not login or not status or isinstance(tariff, (list, dict)):
            raise CabinetError("Изменился формат полей учётной записи")
        accounts.append(_account(_cell_text(login), _cell_text(tariff),
                                 _cell_text(fee), _cell_text(status)))
    return tuple(accounts)


def _account(login: str, tariff: str, fee: str, status: str) -> Account:
    speed = re.search(r"(\d+(?:[.,]\d+)?)\s*Мбит/с", tariff, re.I)
    return Account(
        account=login.rstrip(" ▾▼"),
        status=status,
        tariff=tariff[:speed.start()].strip() if speed else tariff,
        speed_mbps=_parse_number(speed[1]) if speed else None,
        fee_rub=_parse_number(fee),
    )


def _parse_accounts(page: BeautifulSoup) -> tuple[Account, ...]:
    accounts = []
    for row in page.select("tr"):
        cells = [_clean(c.get_text(" ", strip=True)) for c in row.find_all("td", recursive=False)]
        if len(cells) < 5 or "тариф" == cells[1].lower():
            continue
        if not re.search(r"руб|₽", cells[2], re.I):
            continue
        accounts.append(_account(cells[0], cells[1], cells[2], cells[4]))
    if not accounts:
        raise CabinetError("Не удалось распознать таблицу учётных записей")
    return tuple(accounts)


class RegtelClient:
    """Один клиент обслуживает одну учётную запись провайдера."""

    def __init__(self, login: str, password: str):
        self._login = login
        self._password = password
        self._session = requests.Session()

    def __enter__(self) -> "RegtelClient":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def close(self) -> None:
        self._session.close()

    def get_overview(self) -> Overview:
        """Получить свежие данные. При истечении сессии повторить вход один раз."""
        return self._read_first()[0]

    def _read_first(self):
        try:
            page = self._load_overview()
            if page.select_one("#LoginForm_login"):
                self._sign_in(page)
                page = self._load_overview()
                if page.select_one("#LoginForm_login"):
                    raise LoginError("Вход не выполнен. Проверьте данные и наличие капчи.")
            accounts = self._load_accounts(page)
        except requests.RequestException as error:
            raise CabinetError(f"Ошибка связи с кабинетом ({type(error).__name__})") from error
        contracts = [(_clean(o.text), o.get("value")) for o in _contract_options(page)]
        return _parse_overview(page, accounts), contracts

    def get_contracts(self) -> dict[str, Overview]:
        """Read each agreement through the cabinet's locationsList route."""
        first, contracts = self._read_first()
        result = {first.selected_contract: first}
        for number, agreement_id in contracts:
            if number in result:
                continue
            if not agreement_id or not agreement_id.isdecimal():
                raise CabinetError("Нет идентификатора договора")
            try:
                page = self._load_overview(agreement_id)
                if page.select_one("#LoginForm_login"):
                    raise LoginError("Сессия истекла при загрузке договора")
                options = _contract_options(page)
                selected = next((o for o in options if o.has_attr("selected")), None)
                if selected is None and len(options) == 1:
                    selected = options[0]
                if (selected is None or selected.get("value") != agreement_id
                        or _clean(selected.text) != number):
                    raise CabinetError("Кабинет вернул другой договор")
                accounts = self._load_accounts(page)
                result[number] = _parse_overview(page, accounts)
            except requests.RequestException as error:
                raise CabinetError("Ошибка связи при загрузке договора") from error
        return result

    def get_last_payment_dates(self) -> dict[str, date]:
        """Дата последнего принятого пополнения каждого договора."""
        today = datetime.now(ZoneInfo("Europe/Moscow")).date()
        params = {
            "step": 1, "params[1][agrmid]": 0,
            "params[1][dtfrom]": "2000-01-01",
            "params[1][dtto]": (today + timedelta(days=1)).isoformat(),
            "params[1][csv]": 1,
        }
        try:
            for attempt in range(2):
                response = self._session.get(
                    BASE + "payment/history", params=params,
                    timeout=(8, 20), allow_redirects=False,
                )
                response.raise_for_status()
                if not response.is_redirect and b"LoginForm_login" not in response.content:
                    return _last_payment_dates(response.content)
                if not attempt:
                    self.get_overview()
            raise LoginError("Нет доступа к истории платежей")
        except requests.RequestException as err:
            raise CabinetError("Не удалось загрузить историю платежей") from err

    def _load_accounts(self, page: BeautifulSoup) -> tuple[Account, ...]:
        links = page.select(".show-vgroups[url]")
        if not links:
            return _parse_accounts(page)
        if len(links) > 1:
            selected = next((o for o in _contract_options(page) if o.has_attr("selected")), None)
            contract_id = selected.get("value") if selected else None
            links = [link for link in links if link.get("id", "").split("-")[-1] == contract_id]
            if len(links) != 1:
                raise CabinetError("Не удалось определить таблицу выбранного договора")

        link = links[0]
        url = urljoin(ACCOUNT, link["url"])
        if not url.startswith("https://lk.regtel.ru/"):
            raise CabinetError("Неожиданный адрес таблицы услуг")
        agreement_id = link.get("id", "").split("-")[-1]
        token = link.get("crf")
        if not agreement_id or not token:
            raise CabinetError("Нет идентификатора договора или токена таблицы")
        response = self._session.post(
            url,
            data={"agrmid": agreement_id, "YII_CSRF_TOKEN": token},
            headers={"X-Requested-With": "XMLHttpRequest", "Referer": ACCOUNT},
            timeout=(8, 20), allow_redirects=False,
        )
        response.raise_for_status()
        if response.is_redirect:
            raise LoginError("Кабинет перенаправил запрос таблицы услуг")
        try:
            grid = response.json()
        except ValueError:
            raise CabinetError("Вместо JSON таблицы услуг получен другой формат") from None
        return _grid_accounts(grid)

    def _sign_in(self, page: BeautifulSoup) -> None:
        response = self._session.post(
            LOGIN, data=_login_data(page, self._login, self._password),
            timeout=(8, 20), allow_redirects=False,
        )
        response.raise_for_status()

    def _load_overview(self, agreement_id: str | None = None) -> BeautifulSoup:
        url = ACCOUNT if agreement_id is None else f"{ACCOUNT}&agrmid={agreement_id}"
        response = self._session.get(url, timeout=(8, 20), allow_redirects=False)
        if response.is_redirect:
            if urljoin(ACCOUNT, response.headers["Location"]) != LOGIN:
                raise CabinetError("Неожиданное перенаправление кабинета")
            response = self._session.get(LOGIN, timeout=(8, 20), allow_redirects=False)
        response.raise_for_status()
        return BeautifulSoup(response.content, "html.parser", from_encoding="utf-8")
