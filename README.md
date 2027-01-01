# egx-dividends

What an Egyptian share paid out in cash, and what that does to its return.

```bash
python dividends.py COMI.CA ETEL.CA --range 2y
```

```
COMI.CA  Commercial International Bank Egypt (CIB) S.A.E.
  last close 128.60 EGP on 2026-12-31
  payments in the last 12 months: 1
    2026-04-07   6.00 EGP
  trailing 12 months: 6.00 EGP = 4.7% of the last close
  over 2024-12-31 to 2026-12-31: price +63.8%, plus 8.27 EGP paid = +74.4% in total

ETEL.CA  Telecom Egypt Company
  last close 149.11 EGP on 2026-12-31
  payments in the last 12 months: 1
    2026-04-28   1.50 EGP
  trailing 12 months: 1.50 EGP = 1.0% of the last close
  over 2024-12-31 to 2026-12-31: price +350.5%, plus 3.00 EGP paid = +359.5% in total
```

## The problem

Two Egyptian shares can show the same price gain while one of them also paid cash along the way, and a price chart never shows that. Someone comparing a bank share with a telecom share, or deciding whether to hold through an ex-dividend date, needs the payments as a separate number: how much came in, when, and what it does to the total return.

Dividend information for EGX shares is also hard to find in machine-readable form, and what exists is usually a yield percentage with no history behind it.

## What it does

- Lists the dividend payments of any EGX ticker (the `.CA` suffix) inside the period, oldest first, with the date and the amount in pounds.
- Adds up the **trailing 12 months** and shows it as a percentage of the last close. That is a trailing yield: what was actually paid, not a forecast.
- Computes the **total return**: the price change over the period plus the cash paid inside it. No reinvestment is assumed; the cash is simply added.
- Takes several tickers in one call.

## Where the numbers come from

`https://query1.finance.yahoo.com/v8/finance/chart/<SYMBOL>?range=<period>&interval=1d&events=div`, read on 2027-01-01. For EGX shares the symbol carries the `.CA` suffix: `COMI.CA` and `ETEL.CA` both answered with `currency: EGP` and `exchangeName: CAI`.

The dividend events arrive inside the same chart payload as the prices, under `events.dividends`. That is the reason this tool can exist at all: the endpoints that carry ready-made fundamentals, `v7/finance/quote` and `v10/finance/quoteSummary`, answer `Unauthorized`, so a dividend yield cannot be read from them and has to be computed from the payments and the price.

## What it does not do

- It does not promise a dividend, forecast one, or estimate a forward yield. A company can skip a year, and Egyptian companies often pay once a year.
- It does not reinvest the cash. Total return here is price change plus cash received, not a compounded reinvestment return.
- It does not adjust for taxes on dividends, commissions, or the pound.
- The amounts are the ones the source publishes, and they may be adjusted for splits: one of COMI.CA's payments appears as 2.272727 EGP, which is an adjusted figure rather than a clean amount.
- It does not use official exchange data. Yahoo is a third party; the Egyptian Exchange is the authority.

## Files

- `dividends.py` - the tool, standard library only.
- `test_dividends.py` - 12 tests. The window and the total return are tested on small hand-built cases, and the parsing on a saved two years of COMI.CA with its events (`tests/fixtures/comi-2y-div.json`, captured 2027-01-01), so the tests run with no network.

## Run the tests

```bash
python -m unittest -q test_dividends
```
