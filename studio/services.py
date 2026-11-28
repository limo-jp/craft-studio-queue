from decimal import Decimal, ROUND_HALF_UP
import requests


def get_exchange_rate(target_currency="USD", base_currency="KES"):
    fallback_rates = {
        ("KES", "USD"): Decimal("0.0077"),
        ("KES", "EUR"): Decimal("0.0070"),
        ("KES", "GBP"): Decimal("0.0059"),
    }
    target = target_currency.upper()
    base = base_currency.upper()

    if target == base:
        return Decimal("1.0000"), True

    url = f"https://api.frankfurter.dev/v2/rate/{base.lower()}/{target.lower()}"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        rate_val = data.get("rate")
        if rate_val is not None:
            return Decimal(str(rate_val)), True
    except (requests.RequestException, ValueError, KeyError):
        pass

    return fallback_rates.get((base, target), Decimal("1.0000")), False


def convert_amount(amount, rate):
    return (amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)