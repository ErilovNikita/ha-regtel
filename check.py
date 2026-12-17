"""Проверка доступа к личному кабинету РегионТелеком."""
import argparse
import json
from getpass import getpass
from dataclasses import asdict

from regtel import CabinetError, RegtelClient


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("login", help="логин провайдера")
    parser.add_argument("password", nargs="?", help="пароль личного кабинета")
    parser.add_argument("--last-payment-dates", action="store_true", help="даты последних пополнений по договорам")
    args = parser.parse_args()

    try:
        with RegtelClient(args.login, args.password or getpass("Пароль: ")) as client:
            data = (client.get_last_payment_dates() if args.last_payment_dates
                    else asdict(client.get_overview()))
    except CabinetError as error:
        raise SystemExit(str(error)) from None

    print(json.dumps(data, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
