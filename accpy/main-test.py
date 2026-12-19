import sys
import dotenv

from sqlalchemy import create_engine

from accpy.classes.context import ctx
from main import main


if __name__ == "__main__":

    config = dotenv.dotenv_values(".env")
    flag = "db"

    # awkward but this works so ...
    sys.argv.append(config["CONFIG_PATH"])
    sys.argv.append(config["FIELDS_JSON_PATH"])
    sys.argv.append(flag)
    main()
    # ctx.engine = create_engine(config["DB_PATH"])  # testing
    from accpy.classes.model import Record, Conversion
    # rec = Conversion.from_args(0, "1 eur -> 200 USD", "hey there")
    rec = Record.from_args(0, "1 eur", "hey there")
    print(rec)
    from accpy.coreutils.prompt import prompt_double_currency
    # money = prompt_double_currency("USD", "1 eur")
    # print(money)