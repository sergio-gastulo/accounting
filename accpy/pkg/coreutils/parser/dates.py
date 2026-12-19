"""
Date related parsers to isolate module development.
"""
import re
from datetime import date, timedelta
import dateutil.relativedelta as rdelta

from pandas import Period


def parse_intday(day: int, basedate: date) -> date:
    if day <= 0:
        return basedate + timedelta(day)
    return basedate.replace(day=day)


def parse_day(day: str, basedate: date) -> date:
    """Converts `day` to its `datetime` representation."""
    day = day.replace(' ', '')
    try:
        day = int(day)
    except ValueError:  # this is, day in [MONDAY, TUESDAY, etc...
        day = day.upper()
        try:
            dayexpr = getattr(rdelta, day[:2])
        except AttributeError:
            # handle special string cases like 'yesterday'
            if day[:4] == 'YEST':
                return basedate + timedelta(days=-1)
            raise ValueError(
                f"String {day=!r} could not be validated as a valid day string."
            )
        else:
            return basedate + rdelta.relativedelta(weekday=dayexpr(-1))
    else:
        return parse_intday(day, basedate)


def parse_month(month: str) -> int:
    """Converts `month` to its integer representation."""
    month = month.strip()
    try:
        return int(month)
    except ValueError:
        pass
    
    months = ["jan", "feb", "mar", "apr", "may", "jun",
              "jul", "aug", "sep", "oct", "nov", "dec"]
    abbr = month.lower()[:3]
    try:
        return months.index(abbr) + 1
    except ValueError as e:
        # translate error message
        raise ValueError(f"Argument '{month=!r}' is not a valid month.") from e


def get_date_tokens(s : str) -> list[str]:
    """
    Gets date_tokens from string to list for pattern matching.
    Example: '2026-08' changes to '2026 08' but '-5' remains '-5'
    """
    noquotes = re.sub(r"[\"']", "", s).strip()
    tokens = re.sub(r"[\-/\s]+", " ", noquotes)
    if re.match(r"^-", noquotes):
        tokens = f"-{tokens}"
    return tokens.split()


def parse_date(date_input : str | int | date) -> date:
    """
    Parses `date_input` into a valid `datetime.date` object. If it can't be
    parsed, a ValueError is raised.

    Arguments
    ---------
    date_input: str | int
        The argument to be parsed. When `date_input` is `ìnt`, it's passed to 
        _handle_int_date. If it's `str`, the following formats are supported:
        - 'yesterday', 'mo[nday]', 'tu[esday], ...'
        - year[separator]month[separator]day
        - month[separtor]day
        - [+-] day
        - allowed separators: `-`, ` `
    
    Notes
    -----
    - All edgecases can be found in on `tests.parser.TestDateParser`.
    """
    if isinstance(date_input, date):
        return date_input
    
    today = date.today()
    if isinstance(date_input, int):
        return parse_intday(date_input, today)

    tokens = get_date_tokens(date_input)
    match tokens:

        case ['0' | 'today'] | [ ]:
            return today
        case [day]:
            return parse_day(day, today)
        case ["-", day]:
            return parse_day(f"-{day}", today)
        # NOTE: makes no sense 'oct tue', why would you be specifying
        # the name of a day and *the month*? Hence, day is parsed as 
        # a single integer instead of the regular handling of "-1" and 
        # "monday".
        case [month, day]:
            if not re.match(r"\d+", day):
                day, month = month, day
            month = parse_month(month)
            day = int(day)
            return today.replace(day=day, month=month)

        case [year, month, day]:
            day = int(day)
            month = parse_month(month)
            year = int(year)
            year += 2000 if year < 100 else 0
            try:
                return date(year=year, month=month, day=day)
            except ValueError:
                day, year = year, day
            return date(year=year, month=month, day=day)
        case _ :
            raise ValueError(f"Could not parse: {date_input=!r}.")


# TODO: pperiod("may") -> Period("year-may", 'M')
def parse_period(
        period : str | int | Period | None
) -> Period:
    """Parses string and return valid `pandas.Period` class."""

    today_period = Period(date.today(), freq='M')

    # handle types properly 
    if isinstance(period, int):
        return today_period + period
    if period is None:
        return today_period
    if isinstance(period, Period):
        return period
    if not isinstance(period, str):
        raise TypeError(f"Period must be str, int, Period or None.")

    # stripping and checking if null before passing to pandas 
    # pandas can't handle empty strings 
    if not (period := period.strip()):
        return today_period
    
    tokens = get_date_tokens(period)
    match tokens:
        case [increment] if re.match(r"\-?\d+", increment):
            return today_period + int(increment)
        case [month]:
            month = parse_month(month)
            return Period(year=today_period.year,
                          month=month,
                          freq='M')
        case [year, month]:
            if not re.match(r"\d+", year):
                year, month = month, year
            month = parse_month(month)
            year = int(year)
            year += 2000 if year < 100 else 0
            return Period(year=year, month=month, freq='M')
        case [ ]:
            return today_period
        case _ :
            raise ValueError(f"Could not parse {period=}.")