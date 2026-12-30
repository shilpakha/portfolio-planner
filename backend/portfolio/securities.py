"""Search every company and ETF listed on NSE, and every current mutual fund."""
import csv
import logging
import time
from datetime import timedelta

from .models import AssetClass
from .prices import AMFI, _date, _download

logger = logging.getLogger(__name__)

COMPANIES = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
ETFS = "https://nsearchives.nseindia.com/content/equities/eq_etfseclist.csv"
KEEP_FOR = 12 * 60 * 60  # Seconds. The lists change about once a day.
LIMIT = 40
# Shown before anything is typed. Only well-known names to start from, not suggestions to buy.
LARGE = (
    "RELIANCE", "HDFCBANK", "TCS", "BHARTIARTL", "ICICIBANK", "SBIN", "INFY", "HINDUNILVR", "ITC", "LT",
)

_lists = {}


def _shares():
    found = [
        {"symbol": row["SYMBOL"].strip(), "name": row["NAME OF COMPANY"].strip(), "type": "Company"}
        for row in csv.DictReader(_download(COMPANIES), skipinitialspace=True)
    ]
    for row in csv.DictReader(_download(ETFS), skipinitialspace=True):
        name = row["Underlying Asset"].strip()
        if not any(word in name.lower() for word in ("etf", "bees")):
            name += " ETF"  # The list often names only the index, such as "Nifty 50".
        found.append({"symbol": row["Symbol"].strip(), "name": name, "type": "ETF"})
    return found


def _funds():
    rows = []
    for line in _download(AMFI):
        parts = [part.strip() for part in line.split(";")]
        if len(parts) >= 8 and parts[0].isdigit():
            rows.append((_date(parts[-1]), parts))
    newest = max(day for day, _ in rows)
    return [
        {"symbol": parts[0], "name": " - ".join([";".join(parts[3:-4]), *parts[-4:-2]])[:120], "type": "Fund"}
        for day, parts in rows
        if day > newest - timedelta(days=30)  # Leaves out closed funds.
    ]


SOURCES = {AssetClass.EQUITY: _shares, AssetClass.MUTUAL_FUND: _funds}


def _all(kind):
    saved = _lists.get(kind)
    if saved and time.monotonic() - saved[0] < KEEP_FOR:
        return saved[1]
    try:
        found = SOURCES[kind]()
    except Exception:
        logger.exception("The list for %s could not be downloaded.", kind)
        if saved:
            return saved[1]
        raise
    _lists[kind] = (time.monotonic(), found)
    return found


def _rank(item, text):
    symbol, name = item["symbol"].lower(), item["name"].lower()
    if symbol == text:
        return 0
    if name.startswith(text):
        return 1
    if symbol.startswith(text):
        return 2
    return 3 if f" {text}" in name else 4


def search(kind, text):
    """The best matches, and how many there are to search."""
    items = _all(kind)
    text = " ".join(text.lower().split())
    if not text:
        by_symbol = {item["symbol"]: item for item in items} if kind == AssetClass.EQUITY else {}
        return [by_symbol[symbol] for symbol in LARGE if symbol in by_symbol] or items[:LIMIT], len(items)
    words = text.split()
    matches = [
        item for item in items
        if all(word in f"{item['symbol']} {item['name']}".lower() for word in words)
    ]
    matches.sort(key=lambda item: (_rank(item, text), item["name"].lower()))
    return matches[:LIMIT], len(items)
