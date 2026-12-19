import sys
from pathlib import Path

from accpy.classes.context import ctx

from accpy.coreutils.help import acccli
from accpy.coreutils.parser.dates import (parse_date as pdate,
                                        parse_period as pperiod)
from accpy.interfaces.independent import (fopen,
                                        convert_currency as convcurr,
                                        list_classinfo_vars)


#region ========================== interfaces ==================================

def load_db_api_module(*args) -> None:    

    ctx.set(*args)

    # populate global namespace from db_api
    from accpy.classes.model import Record, Conversion
    from accpy.interfaces.db.sqlpandas import fetch

    def load():
        load_plot_module(*args)
    
    exposed = {
        "load": load,
        "Record": Record,
        "Conversion": Conversion,
        "fetch": fetch,
    }
    globals().update(exposed)


def load_plot_module(*args) -> None:

    try:
        ctx.set_plot()
    except RuntimeError:  # user loaded plot directly
        ctx.set(*args)
        ctx.set_plot()
    
    from accpy.interfaces.plot import (barchart_by_datefilter, 
                                     category_time_series, 
                                     savings_plot, 
                                     scattered_outflow, 
                                     plot)
    ctx.set_matplotlib()
    exposed = {
        "p1": barchart_by_datefilter,
        "p2": scattered_outflow,
        "p3": category_time_series,
        "sp": savings_plot,
        "plot": plot
    }
    globals().update(exposed)


#endregion =====================================================================


def main() -> None:
    """Main interface handler."""

    # apply interface
    sys.ps1 = f"(acccli) >>> "

    config_path = Path(sys.argv[1])
    fields_path = Path(sys.argv[2])
    flag = sys.argv[3]

    if flag == 'db':
        load_db_api_module(config_path, fields_path)
    elif flag == 'plot':
        load_plot_module(config_path, fields_path)
    else:
        raise ValueError(f"Invalid {flag=}. Must be 'plot' or 'db'.")

    print("For help, please evaluate acccli().")


if __name__ == "__main__":
    main()
