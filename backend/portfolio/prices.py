"""Latest closing prices: shares and ETFs from NSE, mutual funds from AMFI."""
import csv
import logging
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from django.utils import timezone

from .models import AssetClass, Quote
from .valuation import india_today, quote_key

logger = logging.getLogger(__name__)

NSE = "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{:%d%m%Y}.csv"
AMFI = "https://portal.amfiindia.com/spages/NAVAll.txt"
KEEP_FOR = timedelta(hours=3)
SHARE_SERIES = ("EQ", "BE", "BZ", "SM", "ST")  # Leaves out bonds, which share symbols with companies.


def _download(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=10) as answer:
        return answer.read().decode("utf-8", "replace").splitlines()


def _price(text):
    try:
        price = Decimal(text.strip().replace(",", ""))
    except InvalidOperation:
        return None
    return price if price.is_finite() and price > 0 else None


def _date(text):
    return datetime.strptime(text.strip(), "%d-%b-%Y").date()


def nse_prices(wanted):
    day = india_today()
    for back in range(8):  # Far enough to pass weekends and holidays, which have no file.
        try:
            lines = _download(NSE.format(day - timedelta(days=back)))
        except HTTPError as error:
            if error.code == 404:
                continue
            raise
        found = {}
        for row in csv.DictReader(lines, skipinitialspace=True):
            symbol, series = row["SYMBOL"].strip(), row["SERIES"].strip()
            if symbol in wanted and series in SHARE_SERIES and (price := _price(row["CLOSE_PRICE"])):
                if symbol not in found or series == "EQ":
                    found[symbol] = (price, _date(row["DATE1"]))
        return found
    return {}


def amfi_prices(wanted):
    """Funds can be named by AMFI scheme code or by ISIN."""
    found = {}
    for line in _download(AMFI):
        parts = line.split(";")
        if len(parts) < 6 or not parts[0].strip().isdigit():
            continue
        price = _price(parts[-2])
        for name in {part.strip().upper() for part in parts[:3]} & wanted:
            if price:
                found[name] = (price, _date(parts[-1]))
    return found


SOURCES = {AssetClass.EQUITY: nse_prices, AssetClass.MUTUAL_FUND: amfi_prices}


def refresh(holdings):
    """Look up prices that are missing or old. Returns whether any changed."""
    keys = {quote_key(h) for h in holdings if h.manual_price is None and h.asset_class in SOURCES}
    fresh = Quote.objects.filter(key__in=keys, checked_at__gte=timezone.now() - KEEP_FOR)
    old = keys - set(fresh.values_list("key", flat=True))
    changed = False
    for kind, source in SOURCES.items():
        wanted = {key.split(":", 1)[1] for key in old if key.startswith(f"{kind}:")}
        if not wanted:
            continue
        try:
            found = source(wanted)
        except Exception:
            # The last known price stays, with its date. The next visit tries again.
            logger.exception("Prices for %s could not be downloaded.", kind)
            continue
        logger.warning("Prices for %s: found %d of %d.", kind, len(found), len(wanted))
        _save(kind, found, wanted - found.keys())
        changed = changed or bool(found)
    return changed


def _save(kind, found, missing):
    """Save in single steps, in a fixed order, so two visits at the same moment don't collide."""
    now = timezone.now()
    Quote.objects.bulk_create(
        [
            Quote(key=f"{kind}:{name}", price=price, as_of=as_of, checked_at=now)
            for name, (price, as_of) in sorted(found.items())
        ],
        update_conflicts=True,
        unique_fields=["key"],
        update_fields=["price", "as_of", "checked_at"],
    )
    # Not found this time: note the check, and keep any earlier price.
    Quote.objects.bulk_create(
        [Quote(key=f"{kind}:{name}", checked_at=now) for name in sorted(missing)],
        update_conflicts=True,
        unique_fields=["key"],
        update_fields=["checked_at"],
    )


def saved_quotes():
    return {quote.key: quote for quote in Quote.objects.filter(price__isnull=False)}
