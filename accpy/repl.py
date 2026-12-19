import sys
from argparse import (ArgumentParser,
                      Namespace)
import __main__

import pandas

from accpy.coreutils.paths import PYTHON_MODULE
from accpy.classes.context import ctx
from accpy.classes.model import Record, Conversion

import accpy.coreutils.help as help_
import accpy.coreutils.parser.dates as parser_dates
import accpy.interfaces.plot as plot
import accpy.interfaces.independent as indep


def parse_args(argv: list[str] | None = None) -> Namespace:

    parser = ArgumentParser(
        prog=f"-m {PYTHON_MODULE.name}",
        description="Manage your accounting information with accpy.",
    )
    parser.add_argument('--config-path',
                        help="Pass custom configuration file.")
    parser.add_argument('--fields-path',
                        help="Pass category fields.")
    return parser.parse_args(argv)


def populate_globals():
    """Populate `vars(__main__)` as in a header import."""
    global_dict = {
        "ctx": ctx,
        "pd": pandas,
        "pdate": parser_dates.parse_date,
        "pperiod": parser_dates.parse_period,
        "plot": plot,
        "Record": Record,
        "Conversion": Conversion,
        "acccli": help_.acccli,
        "fopen": indep.fopen,
        "convcurr": indep.convert_currency,
        "list_classinfo_vars": indep.list_classinfo_vars
    }
    globals: dict = vars(__main__)
    globals.update(global_dict)


def main():
    sys.ps1 = f"{PYTHON_MODULE.name} >>> "
    args = parse_args()
    ctx.set(args.config_path, args.fields_path)
    ctx.set_plot()
    ctx.set_matplotlib()
    populate_globals()
    return 0
