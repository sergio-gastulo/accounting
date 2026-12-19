
import pandas as pd

from sqlalchemy import Select, select, update
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from accpy.classes.context import ctx
from accpy.classes.model import Record, Conversion
from accpy.coreutils.functools import type_check

from .sql import (parse_semantic_query,
                  sql_kwargs_query,)
from .dataframe import (has_recordid,
                        sanitize_df,
                        pprint_df,)


MAX_LINES_DATABASE = 20
PARSE_DATE_FORMAT = "%Y-%m-%d"
OVERWRITE_IF_DF_HAS_INDEX = False
ACCESSOR_ALIAS = "recorddb"


def raw_update(df: pd.DataFrame) -> None:
    """Writes `df` to database.
    
    No further actions are performed."""

    if df.index.name == Record.id.key:
        df = df.reset_index()

    asdict = df.to_dict(orient='records')
    with Session(ctx.engine) as session:
        try:
            session.execute(update(Record), asdict)
        except SQLAlchemyError as e:
            if "UPDATE statement" in str(e):
                raise ValueError(f"Could not update to database. Consider"
                                 " removing 'id' columns / indexes from "
                                 "DataFrame.") from e
            raise
        session.commit()


def write(
        df: pd.DataFrame,
        overwrite: bool = OVERWRITE_IF_DF_HAS_INDEX
) -> None:
    """Writes `df` to `Record`.
    
    Notes
    -----
    * Does not perform validation of `df`. This is not intended
    to be exposed to users whatsoever.
    * If there is an index column (`has_recordid` evaluates to `True`),
    then it will force overwrite to be set to `True`.
    """

    if (hasid := has_recordid(df)) and not overwrite:
        raise ValueError("DataFrame contains index data. Double-check"
                         " or set overwrite=True.")

    header = "Actions commited."
    if hasid:
        raw_update(df)
    else:
        df.to_sql(Record.__tablename__, ctx.engine,
                  if_exists="append",
                  index=False)
    pprint_df(df, header=header)



@pd.api.extensions.register_dataframe_accessor(ACCESSOR_ALIAS)
class RecordAccessor:

    def __init__(self, pandasobj):
        self.categories = list(ctx.categories_dict.keys())
        self._obj = sanitize_df(pandasobj, self.categories)

    def write(
            self,
            *,
            overwrite: bool = OVERWRITE_IF_DF_HAS_INDEX
    ):
        df = self._obj
        write(df, overwrite=overwrite)


@type_check()
def sqlalchemy_fetch(q: Select, entity = Record) -> pd.DataFrame:
    try:
        df = pd.read_sql(q, ctx.engine,
                         index_col=entity.id.key,
                         parse_dates={entity.date.key: PARSE_DATE_FORMAT})
    except pd.errors.DatabaseError:
        raise ValueError(f"Database error found. More likely wrong" 
                         f"query: {q=!r}.")
    return df


def fetch(
        semantic_filter: str | None = None,
        /,
        *, 
        limit: int | None = None,
        **kwargs
) -> pd.DataFrame:
    """
    Fetches records from database.
    Relies on `parse_semantic_query` to approve parsing.

    Parameters
    ----------
    semantic_filter
        A textual filter expression.
    limit
        Maximum number of records to return. Optional.
    kwargs
        Filter by kwargs instead of `semantic_filter`. The latter
        must be set to None or `ValueError` is raised.

    Notes
    -----
    - When `semantic_filter` is omitted, it will default to `True`.
    - Results are ordered by `Record.id` (desc) and limited by `limit` if 
    provided.
    """

    if kwargs:
        if semantic_filter:
            raise ValueError(f"Can't specify {semantic_filter=!r} with" 
                             "kwargs filtering.")
        stmt = sql_kwargs_query(**kwargs)
    else:
        # even if None, it still parses to True.
        stmt = parse_semantic_query(semantic_filter)

    stmt = stmt.limit(limit) if limit else stmt
    stmt = stmt.order_by(Record.id.desc())
    return sqlalchemy_fetch(stmt)


@staticmethod
def read_conversion(
        limit: int = MAX_LINES_DATABASE,
) -> None:
    """Simple conversion reader. No support for df return yet."""
    stmt = select(Conversion)\
           .limit(limit)\
           .order_by(Conversion.date.desc())
    df = sqlalchemy_fetch(stmt, Conversion)
    pprint_df(df)
Conversion.read = read_conversion


@staticmethod
def read(
        semantic_filter: str | None = None,
        limit: int = MAX_LINES_DATABASE,
):
    """
    Reads records from database.
    Relies on `fetch` to fetch records.

    Parameters
    ------
    semantic_filter
        A textual filter expression. Supported patterns:
        - str columns: exact match, `LIKE` wildcard, or regex
        - int columns: exact match or numeric range
        - float columns: numeric range only
    limit
        Maximum number of records to return. Defaults to 20.

    Notes
    - When `semantic_filter` is omitted, the user may be prompted interactively.
    - Results are ordered by `Record.id` (desc) and limited by `limit`.
    - To use SQL, use `sql: SELECT ...` (only SELECT statements are supported).
    """
    if semantic_filter is None:
        semantic_filter = input("Type your semantic filter: ")
    df = fetch(semantic_filter, limit=limit)
    pprint_df(df)
Record.read = read