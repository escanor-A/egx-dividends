#!/usr/bin/env python3
"""What an Egyptian share actually paid out, and what that does to the return.

    python dividends.py COMI.CA
    python dividends.py COMI.CA ETEL.CA --range 2y

Prices and dividend events come from Yahoo Finance's chart endpoint for EGX
tickers (the .CA suffix). The payments are the ones the source publishes; they
can be adjusted for splits, and nothing here promises a future dividend.
"""

import argparse
import datetime
import json
import sys
import urllib.parse
import urllib.request

CHART = "https://query1.finance.yahoo.com/v8/finance/chart/%s"
RANGES = ("1y", "2y", "5y", "max")
TRAILING_DAYS = 365


def fetch(symbol, span, timeout=30):
    query = urllib.parse.urlencode({"range": span, "interval": "1d", "events": "div"})
    url = CHART % urllib.parse.quote(symbol) + "?" + query
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (egx-dividends)"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))

    chart = payload.get("chart") or {}
    if chart.get("error"):
        raise SystemExit("%s: the data source said %s" % (symbol, chart["error"].get("description")))
    results = chart.get("result") or []
    if not results:
        raise SystemExit("%s: no data came back" % symbol)
    return results[0]


def closes(result):
    """The (date, close) pairs, dropping days with no close."""
    stamps = result.get("timestamp") or []
    values = (result.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    pairs = []
    for stamp, value in zip(stamps, values):
        if value is None:
            continue
        day = datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).date()
        pairs.append((day, float(value)))
    return pairs


def payments(result):
    """The dividend payments the source lists, oldest first."""
    events = (result.get("events") or {}).get("dividends") or {}
    found = []
    for entry in events.values():
        stamp = int(entry.get("date") or 0)
        day = datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).date()
        found.append((day, float(entry.get("amount") or 0)))
    found.sort()
    return found


def trailing(found, last_day, days=TRAILING_DAYS):
    """The payments inside the window that ends on the last trading day."""
    start = last_day - datetime.timedelta(days=days)
    return [(day, amount) for day, amount in found if start < day <= last_day]


def total_return(pairs, found):
    """Price change plus the cash paid inside the period, as one number."""
    if len(pairs) < 2:
        return None
    first_day, first_close = pairs[0]
    last_day, last_close = pairs[-1]
    cash = sum(amount for day, amount in found if first_day <= day <= last_day)
    return (last_close + cash) / first_close - 1.0, cash


def money(value):
    return "{:,.2f}".format(value)


def percent(value):
    return "%+.1f%%" % (value * 100)


def describe(symbol, result):
    pairs = closes(result)
    if len(pairs) < 2:
        raise SystemExit("not enough trading days to say anything")
    found = payments(result)
    last_day, last_close = pairs[-1]
    recent = trailing(found, last_day)

    name = (result.get("meta") or {}).get("longName") or symbol
    lines = ["%s  %s" % (symbol, name)]
    lines.append("  last close %s EGP on %s" % (money(last_close), last_day))

    if recent:
        lines.append("  payments in the last 12 months: %d" % len(recent))
        for day, amount in recent:
            lines.append("    %s   %s EGP" % (day, money(amount)))
        total = sum(amount for _, amount in recent)
        lines.append("  trailing 12 months: %s EGP = %.1f%% of the last close"
                     % (money(total), total / last_close * 100))
    else:
        lines.append("  payments in the last 12 months: none in the source")

    counted = total_return(pairs, found)
    if counted:
        change, cash = counted
        price_change = pairs[-1][1] / pairs[0][1] - 1.0
        lines.append("  over %s to %s: price %s, plus %s EGP paid = %s in total"
                     % (pairs[0][0], last_day, percent(price_change), money(cash), percent(change)))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="What an EGX share paid in dividends.")
    parser.add_argument("symbols", nargs="+", help="EGX tickers, for example COMI.CA")
    parser.add_argument("--range", default="2y", choices=RANGES, help="how far back (default 2y)")
    args = parser.parse_args(argv)

    for index, symbol in enumerate(args.symbols):
        if index:
            print()
        try:
            print(describe(symbol, fetch(symbol, args.range)))
        except SystemExit as problem:
            print("%s: %s" % (symbol, problem))

    print("\nPayments are the ones the data source lists, and they may be adjusted for splits. "
          "A past dividend is not a promise of a future one; this is not advice.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
