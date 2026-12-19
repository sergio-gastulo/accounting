"""
Not to populate main.py with interface-independent functions, 
they're defined from an already loaded `ctx`. Remember, these functions cannot
be imported from other any other `coreutils` submodule, since we more likely 
would end up in some sort of ImportError: circular import.
It's okay if most of them are just wrappers.
"""
from pathlib import Path
import __main__

from accpy.classes.context import ctx
from accpy.classes.model import Entity
from accpy.coreutils.file import file_open


def fopen(p: Path) -> Path:
    """
    Opens a file `p` with `ctx.editor`.

    Arguments
    ---------
    p
        Path to be opened.
    """
    p = file_open(p, ctx.editor, opendir=True)
    return p


def convert_currency(
        base: float | int,
        basecurr: str, 
        targetcurr: str
) -> float:
    """
    Convert a (amount, currency) pair into a target currency. 

    Arguments
    ---------
    base
        The base amount.
    basecurr
        The currency associated to base.
    targetcurr
        To which currency the (amount, currency) pair should me converted to.

    Notes
    -----
    - This relies on `ctx.exchange_dict`. If None is associated, function will 
    fail ungracefully.
    """
    
    # ensure ctx.exchange_dictionary exists.
    if ctx.exchange_dictionary is None:
        err =   f"Argument ctx.exchange_dictionary is None." \
                f"Consider evaluating `load()` to fetch the dictioanry."
        raise ValueError(err)

    exchange = ctx.exchange_dictionary
    # not type-checking arguments ...
    # but checking if they actually exist in exchange
    basecurr = basecurr.lower()
    targetcurr = targetcurr.lower()
    try:
        val = base * exchange[basecurr][targetcurr]
        return val
    except KeyError:
        err =   f"Arguments {basecurr=} and {targetcurr=}" \
                f"are no where to be found in dictionary: {exchange}."
        raise ValueError(err)


def list_classinfo_vars(classinfo):
    """
    List entities in the main scope that match the given `classinfo` 
    via `isinstance`.
    """
    g = vars(__main__)
    for key, val in g.items():
        if isinstance(val, classinfo):
            print(key)


@classmethod
def list_write_pending(cls):
    """List cls instances whose `id` is `None`."""
    g = vars(__main__)
    pending = []
    for key, val in g.items():
        if (isinstance(val, cls) and
            hasattr(val, "id") and
            getattr(val, "id") is None):
            pending.append(key)
    print(", ".join(pending))
Entity.list_write_pending = list_write_pending