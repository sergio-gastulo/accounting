from unittest import TestCase
from typing import Callable
import datetime

from pandas import Period

from pkg.coreutils.parser.dates import (parse_date,
                                        parse_day,
                                        parse_month,
                                        parse_period,
                                        get_date_tokens,)
from tests._shared import (TODAY,
                           Patcher)

TEST_MODULE = 'pkg.coreutils.parser.dates'
def patchthis(f: Callable | str, **kwargs) -> Patcher:
    return Patcher(TEST_MODULE, f, **kwargs)


class TestDayParser(TestCase):

    base = datetime.date(2000, 1, 1)

    def test_day_str(self):
        uinput = "monday"
        expected = datetime.date(1999, 12, 27) # monday of *that* week
        self.assertEqual(expected, parse_day(uinput, self.base))

    def test_day_ahead_str(self):
        uinput = "sunday"
        # despite sunday being one day ahead, we are expecting the one 
        # from the previous week
        expected = datetime.date(1999, 12, 26) # prev week sunday 
        self.assertEqual(expected, parse_day(uinput, self.base))

    def test_int_str(self):
        uinput = "   6  "
        expected = datetime.date(2000, 1, 6)
        self.assertEqual(expected, parse_day(uinput, self.base))

    def test_negative_int_str(self):
        uinput = "   - 1  "
        expected = datetime.date(1999, 12, 31)
        self.assertEqual(expected, parse_day(uinput, self.base))

    def test_yesterday(self):
        uinput = "yesterday"
        expected = datetime.date(1999, 12, 31)
        self.assertEqual(expected, parse_day(uinput, self.base))

    def test_unparsable(self):
        bad = [
            'any',
            'foooo bar baaaaz',
            ''
        ]
        for uinput in bad:
            with self.assertRaises(ValueError):
                parse_day(uinput, self.base)


class TestGetDateTokens(TestCase):

    def test_cases(self):
        cases = [
            ("2026-08",                     ["2026", "08"]),
            ("2026-12-31",                  ["2026", "12", "31"]),
            ("  -5    ",                    ["-", "5"]),
            ("  -      5    ",              ["-", "5"]),
            ("0",                           ["0"]),
            ("today",                       ["today"]),
            ("oct 10",                      ["oct", "10"]),
            ("   2025     10    31",        ["2025", "10", "31"]),
            ("   2025 -    10     31    ",  ["2025", "10", "31"]),
            ("'2025-11-11'",                ["2025", "11", "11"]),
            ('"   2021  08   12 "',         ["2021", "08", "12"]),
            ('24    october   ',            ["24", "october"]),
            (' 43 / 12',                    ["43", "12"]),
        ]
        for s, expected in cases:
            with self.subTest(s=s):
                self.assertEqual(get_date_tokens(s), expected)


class TestMonth(TestCase):

    def test_simplearg(self):
        cases = [
            ("JANUARY", 1),
            ("   OCT    ", 10),
            ("december    ", 12)
        ]
        for uinput, expected in cases:
            with self.subTest(month=uinput):
                parsed = parse_month(uinput)
                self.assertEqual(parsed, expected)


class TestDateParser(TestCase):

    def test_date(self):
        cases = [
            (10,                TODAY.replace(day=10)),
            (0,                 TODAY),
            ('-5',              TODAY + datetime.timedelta(days=-5)),
            (-5,                TODAY + datetime.timedelta(days=-5)),
            ('10',              TODAY.replace(day=10)),
            ('10 08',           TODAY.replace(month=10, day=8)),
            ('  2025-12 31 ',   datetime.date(year=2025, month=12, day=31)), 
            ('  2025-12-31 ',   datetime.date(year=2025, month=12, day=31)), 
            ('2025 12 31',      datetime.date(year=2025, month=12, day=31)), 
            ('25 12 31',        datetime.date(year=2025, month=12, day=31)), 
            ('today',           TODAY),
            ('0',               TODAY),
            ('',                TODAY),
            ('10-08',           TODAY.replace(month=10, day=8)),
            ('\'10-08\'',       TODAY.replace(month=10, day=8)),
            ('oct 20',          TODAY.replace(month=10, day=20)),
            ('20 oct',          TODAY.replace(month=10, day=20)),
            ('2025 oct 21',     datetime.date(2025, 10, 21)),
        ]
        for date, expected in cases:
            with self.subTest(date_input=date):
                self.assertEqual(parse_date(date), expected)

    def test_date_err(self):
        cases = [
            99,
            'foo',
            'foo bar baz',
            '99',
            'dasads ads -asd asd asd das'
        ]
        for date_input in cases:
            with self.subTest(date_input=date_input):
                with self.assertRaises(ValueError):
                    parse_date(date_input)

    def test_special_strings(self):
        specials = [
            "yesterday",
            "           yester  ",
            "            monday        ",
            "su"
        ]
        for special in specials:
            with self.subTest(special=special):
                # just ensure parse_day is being called with good arguments
                with patchthis(parse_day) as mocked:
                    parse_date(special)
                day, _ = mocked.call_args.args
                self.assertEqual(day, special.strip())


class TestPeriodParser(TestCase):

    today_per = Period(TODAY, freq='M')

    def test_period(self):
        cases = [
            (5,                         self.today_per + 5),
            (-6,                        self.today_per - 6),
            (None,                      self.today_per),
            ('2024-12',                 Period('2024-12')),
            ('2024 12',                 Period('2024-12')),
            ('       24 12',            Period('2024-12')),
            ('24 / 12',                 Period('2024-12')),
            ('24 - 12',                 Period('2024-12')),
            (self.today_per,            self.today_per),
            ('       ',                 self.today_per),
            (' 5   ',                   self.today_per + 5),
            (' 24 october   ',          Period("2024-10")),
            (' oct 2024',               Period("2024-10")),
            ('october  ',               Period(year=self.today_per.year,
                                               month=10,
                                               freq='M')),
        ]
        for period, expected_period in cases:
            with self.subTest(period=period):
                self.assertEqual(
                    parse_period(period), 
                    expected_period
                )