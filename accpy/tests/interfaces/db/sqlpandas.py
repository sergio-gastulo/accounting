from unittest import TestCase, skip
from unittest.mock import MagicMock, patch
import datetime

import pandas as pd
from sqlalchemy import select, true

from pkg.classes.model import Record
from pkg.classes.context import ctx
from pkg.interfaces.db.sql import (parse_semantic_query,
                                   sql_kwargs_query,)
from pkg.interfaces.db.dataframe import (has_recordid,
                                         pprint_df,
                                         sanitize_df)
from pkg.interfaces.db.sqlpandas import (raw_update,
                                         write,
                                         sqlalchemy_fetch,
                                         fetch,)

from tests._shared import (Patcher,
                           mem_engine)


TEST_MODULE = 'pkg.interfaces.db.sqlpandas'
def patchf(f, **kwargs):
    return Patcher(TEST_MODULE, f, **kwargs)


class WriterTestClass(TestCase):

    def setUp(self):
        ctx.engine = mem_engine()
        return super().setUp()

    def tearDown(self):
        ctx.engine = None
        return super().tearDown()


class TestRawUpdate(WriterTestClass):

    args = {"date": pd.to_datetime("2024-10-12"),
            "amount": -5,
            "currency": "EUR",
            "description": "foo",
            "category": "bar"}

    def populate_from_args(self) -> int:
        record = Record(**self.args)
        record.validate_category = MagicMock(return_value=True)
        id_ = record.write()
        return id_

    def test_id_in_col(self):
        id_ = self.populate_from_args()
        df = pd.DataFrame([self.args])
        df["id"] = id_
        df["amount"] = 3232
        raw_update(df)
        record = Record.get(id_)
        self.assertEqual(record.amount, int(df.loc[0, "amount"]))

    def test_id_in_index(self):
        id_ = self.populate_from_args()
        df = pd.DataFrame([self.args])
        df["id"] = id_
        df["amount"] = 443
        df.set_index("id", inplace=True)
        raw_update(df)
        record = Record.get(id_)
        self.assertEqual(record.amount, int(df.loc[id_, "amount"]))

    def test_id_doesnt_match_raises(self):
        id_ = self.populate_from_args()
        df = pd.DataFrame([self.args])
        df["id"] = id_ + 9999999
        df["amount"] = 3434
        with self.assertRaises(ValueError):
            raw_update(df)


class TestWrite(WriterTestClass):

    def test_df_has_no_id(self):
        df = pd.DataFrame([{"date" : "2024-10-12", 
                            "amount": -5,
                            "currency" : "EUR",
                            "description": "any",
                            "category" : "invalid"}])
        df.to_sql = MagicMock()
        with (patchf(has_recordid, return_value=False) as mock_recordid,
              patchf(pprint_df) as mock_pprint):
            write(df)
        df.to_sql.assert_called_once()
        mock_recordid.assert_called_once_with(df)
        mock_pprint.assert_called_once()

    def test_df_has_id_but_no_overwrite(self):
        df = pd.DataFrame({"id": [0, 1],
                           "date" : "2024-10-12", 
                           "amount": [1, 2],
                           "currency" : "EUR",
                           "description": "any",
                           "category" : "doesn't matter"})
        df.to_sql = MagicMock()
        with (patchf(has_recordid, return_value=True) as mock_recordid,
              patchf(pprint_df) as mock_print,
              self.assertRaises(ValueError)):
            write(df, overwrite=False)
        df.to_sql.assert_not_called()
        mock_print.assert_not_called()
        mock_recordid.assert_called_once_with(df)

    def test_df_has_id(self):
        df = pd.DataFrame({"id": [0, 1],
                           "date" : "2024-10-12", 
                           "amount": [1, 2],
                           "currency" : "EUR",
                           "description": "any",
                           "category" : "doesn't matter"})
        with (patchf(raw_update) as mock_raw,
              patchf(pprint_df) as mock_print):
            write(df, overwrite=True)
        mock_print.assert_called_once()
        mock_raw.assert_called_once_with(df)


class TestRecordAccessor(TestCase):
    def test_validate_called(self):
        df = pd.DataFrame.from_dict({"a": [1, 2], "b": [3, 4]})
        ctx.categories_dict = MagicMock()
        ctx.categories_dict.keys = MagicMock(return_value=[1, 2, 3])
        with patchf(sanitize_df, return_value=df) as mocked:
            self.assertIsInstance(df.recorddb.categories, list)
        mocked.assert_called_once()
        obj, _ = mocked.call_args.args
        self.assertTrue(df.equals(obj))


    def test_write_called(self):
        df = pd.DataFrame.from_dict({"a": [1, 2], "b": [3, 4]})
        with (patchf(write) as mock_write,
              patchf(sanitize_df) as mock_sanitize):
            df.recorddb.write()
        mock_write.assert_called_once()


class TestSQLAlchemyFetch(WriterTestClass):
    # It's basically a simple pandas wrapper, no need to test
    def test_value_err(self):
        with patch('pandas.read_sql',
                   side_effect=pd.errors.DatabaseError) as mock_pd:
            with self.assertRaises(ValueError):
                sqlalchemy_fetch(select(Record))
        mock_pd.assert_called_once()


class TestFetch(TestCase):

    def test_kwargs_and_semantic_filter_raise(self):
        with self.assertRaises(ValueError):
            fetch("hey there", foo="foo", bar="bar")

    def test_kwargs_calls(self):
        mock_query = select(Record).where(true())
        with (patchf(sql_kwargs_query,
                     return_value=mock_query) as mock_sqlkwargs,
              patchf(parse_semantic_query) as mock_psemantic,
              patchf(sqlalchemy_fetch) as mock_sqalchemy_fetch):  
            q = fetch(date=datetime.date.today(), description="foo")
        args, kwargs = mock_sqlkwargs.call_args
        self.assertEqual(args, ())
        self.assertIn("date", kwargs)
        self.assertIn("description", kwargs)
        mock_sqalchemy_fetch.assert_called_once()
        mock_psemantic.assert_not_called()
        self.assertTrue(q.compare(mock_query
                                  .order_by(Record.id.desc())))

    def test_semantic_calls(self):
        mock_query = select(Record).where(true())
        query = "this is a test"
        with (patchf(parse_semantic_query,
                     return_value=mock_query) as mock_psemantic,
              patchf(sql_kwargs_query) as mock_sqlkwargs,
              patchf(sqlalchemy_fetch) as mock_sqalchemy_fetch):  
            q = fetch(query)
        args, kwargs = mock_psemantic.call_args
        self.assertEqual(kwargs, {})
        self.assertIn(query, args)
        mock_sqalchemy_fetch.assert_called_once()
        mock_sqlkwargs.assert_not_called()
        self.assertTrue(q.compare(mock_query
                                  .order_by(Record.id.desc())))


@skip(reason="Really? It is a direct pandas call so...")
class TestReadConversion(TestCase):
    pass

@skip(reason="Just a wrapper for `fetch`")
class TestRead(TestCase):
    pass