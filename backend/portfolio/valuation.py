"""What holdings cost, what they are worth now, and their yearly return (XIRR)."""
from collections import namedtuple
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

BUY, SELL = "buy", "sell"
ZERO = Decimal("0")
LOWEST, HIGHEST = -0.9999, 100.0  # Yearly returns from -99.99% to 10,000%.

Value = namedtuple("Value", "invested price price_date is_manual market_value gain xirr flows")


def india_today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()


def money(value):
    return None if value is None else value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def position(transactions):
    """Units held and what they cost, by the average cost method. Raises ValueError if too many are sold."""
    units = cost = ZERO
    for t in sorted(transactions, key=lambda t: (t.date, t.kind != BUY, t.pk or 0)):
        if t.kind == BUY:
            units += t.units
            cost += t.units * t.price
        else:
            if t.units > units:
                raise ValueError(f"On {t.date:%d %b %Y} this would sell more units than were held.")
            cost -= cost * t.units / units
            units -= t.units
    return units, cost


def xirr(flows):
    """The yearly rate that balances dated amounts, as in Excel. Money paid in is negative.

    Returns None when there is no answer, such as when everything happened on one day.
    """
    if len({day for day, _ in flows}) < 2:
        return None
    start = min(day for day, _ in flows)
    timed = [((day - start).days / 365, float(amount)) for day, amount in flows]

    def balance(rate):
        return sum(amount / (1 + rate) ** years for years, amount in timed)

    low, high = LOWEST, HIGHEST
    if balance(low) * balance(high) >= 0:
        return None
    low_is_positive = balance(low) > 0
    for _ in range(100):
        middle = (low + high) / 2
        if (balance(middle) > 0) == low_is_positive:
            low = middle
        else:
            high = middle
    return low


def percent(rate):
    return None if rate is None else money(Decimal(str(rate * 100)))


def quote_key(holding):
    return f"{holding.asset_class}:{holding.symbol.strip().upper()}"


def value(holding, quotes):
    transactions = list(holding.transactions.all())
    invested = position(transactions)[1] if transactions else holding.units * holding.avg_cost
    price = price_date = None
    is_manual = holding.manual_price is not None
    if is_manual:
        price = holding.manual_price
    elif quote := quotes.get(quote_key(holding)):
        price, price_date = quote.price, quote.as_of
    # Nothing left means a value of zero, whatever the price.
    market_value = ZERO if holding.units == 0 else None if price is None else holding.units * price
    flows = None
    if transactions and market_value is not None:
        flows = [(t.date, t.units * t.price * (-1 if t.kind == BUY else 1)) for t in transactions]
        if market_value:
            flows.append((india_today(), market_value))
    return Value(
        invested, price, price_date, is_manual, market_value,
        None if market_value is None else market_value - invested,
        xirr(flows) if flows else None, flows,
    )


def summarise(holdings, quotes):
    """Totals over the holdings that have a price, so cost and worth cover the same things."""
    values = [value(holding, quotes) for holding in holdings]
    priced = [v for v in values if v.market_value is not None]
    dated = [v for v in priced if v.flows]
    invested = sum((v.invested for v in priced), ZERO)
    market_value = sum((v.market_value for v in priced), ZERO)
    return {
        "holdings": len(values),
        "invested": money(invested),
        "market_value": money(market_value),
        "gain": money(market_value - invested),
        "gain_percent": money((market_value - invested) / invested * 100) if invested else None,
        "xirr": percent(xirr([flow for v in dated for flow in v.flows])),
        "without_price": len(values) - len(priced),
        "without_dates": len(priced) - len(dated),
    }
