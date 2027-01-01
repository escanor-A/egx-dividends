import datetime
import json
import os
import unittest

import dividends

HERE = os.path.dirname(os.path.abspath(__file__))


def stamp(day):
    return int(datetime.datetime(day.year, day.month, day.day,
                                 tzinfo=datetime.timezone.utc).timestamp())


def result_from(closes, divs=(), start=datetime.date(2026, 1, 1)):
    days = []
    day = start
    for _ in closes:
        days.append(stamp(day))
        day += datetime.timedelta(days=1)
    events = {}
    for day, amount in divs:
        events[str(stamp(day))] = {"amount": amount, "date": stamp(day)}
    return {"meta": {"longName": "Test Company"},
            "timestamp": days,
            "events": {"dividends": events},
            "indicators": {"quote": [{"close": list(closes)}]}}


class ReadingThePayments(unittest.TestCase):
    def test_payments_come_out_oldest_first(self):
        result = result_from([10.0, 11.0, 12.0],
                             divs=[(datetime.date(2026, 3, 1), 0.5),
                                   (datetime.date(2026, 1, 15), 0.25)])
        found = dividends.payments(result)
        self.assertEqual([day for day, _ in found],
                         [datetime.date(2026, 1, 15), datetime.date(2026, 3, 1)])
        self.assertEqual([amount for _, amount in found], [0.25, 0.5])

    def test_a_share_that_pays_nothing(self):
        self.assertEqual(dividends.payments(result_from([10.0, 11.0])), [])


class TheTrailingWindow(unittest.TestCase):
    def test_only_the_last_year_counts(self):
        found = [(datetime.date(2025, 4, 8), 2.0), (datetime.date(2026, 4, 7), 6.0)]
        recent = dividends.trailing(found, datetime.date(2026, 12, 31))
        self.assertEqual(recent, [(datetime.date(2026, 4, 7), 6.0)])

    def test_a_payment_on_the_last_day_counts(self):
        found = [(datetime.date(2026, 12, 31), 1.0)]
        self.assertEqual(len(dividends.trailing(found, datetime.date(2026, 12, 31))), 1)


class TheTotalReturn(unittest.TestCase):
    def test_price_change_plus_cash(self):
        pairs = [(datetime.date(2026, 1, 1), 100.0), (datetime.date(2026, 12, 31), 110.0)]
        found = [(datetime.date(2026, 6, 1), 5.0)]
        change, cash = dividends.total_return(pairs, found)
        self.assertAlmostEqual(change, 0.15, places=6)
        self.assertEqual(cash, 5.0)

    def test_a_payment_before_the_period_is_not_counted(self):
        pairs = [(datetime.date(2026, 1, 1), 100.0), (datetime.date(2026, 12, 31), 110.0)]
        found = [(datetime.date(2025, 6, 1), 5.0)]
        change, cash = dividends.total_return(pairs, found)
        self.assertEqual(cash, 0.0)
        self.assertAlmostEqual(change, 0.10, places=6)


class TheReport(unittest.TestCase):
    def test_it_names_the_payment_and_the_yield(self):
        result = result_from([100.0, 100.0],
                             divs=[(datetime.date(2026, 1, 1), 5.0)])
        text = dividends.describe("TEST.CA", result)
        self.assertIn("TEST.CA", text)
        self.assertIn("5.00 EGP", text)
        self.assertIn("5.0% of the last close", text)
        self.assertIn("in total", text)

    def test_a_share_with_no_payment_says_so(self):
        text = dividends.describe("TEST.CA", result_from([100.0, 101.0]))
        self.assertIn("none in the source", text)


class TheSavedTwoYears(unittest.TestCase):
    """A real two years of COMI.CA with its dividend events, saved 2027-01-01."""

    def setUp(self):
        with open(os.path.join(HERE, "tests", "fixtures", "comi-2y-div.json"), encoding="utf-8") as handle:
            self.result = json.load(handle)["chart"]["result"][0]
        self.found = dividends.payments(self.result)

    def test_two_payments_in_two_years(self):
        self.assertEqual(len(self.found), 2)

    def test_the_second_payment_is_the_six_pound_one(self):
        self.assertAlmostEqual(self.found[-1][1], 6.0, places=2)

    def test_only_one_payment_falls_in_the_last_year(self):
        last_day = dividends.closes(self.result)[-1][0]
        self.assertEqual(len(dividends.trailing(self.found, last_day)), 1)

    def test_the_report_runs(self):
        text = dividends.describe("COMI.CA", self.result)
        self.assertIn("trailing 12 months", text)


if __name__ == "__main__":
    unittest.main()
