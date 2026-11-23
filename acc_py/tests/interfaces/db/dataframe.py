from unittest import TestCase
from unittest.mock import patch, MagicMock
import io
import datetime

import pandas as pd

from pkg.classes.context import ctx
from pkg.classes.model import Record
from pkg.interfaces.db.dataframe import (DATE_YEAR_FORMAT,
                                         DATE_MONTH_FORMAT,
                                         DATE_DAY_FORMAT,
                                         pprint_df,
                                         is_datetime,
                                         is_record_like,
                                         has_recordid,
                                         sanitize_df,
                                         raw_update,
                                         write,
                                         get_date_pprint_format,)
from tests._shared import (TODAY,
                           Patcher,
                           mem_engine,)


TEST_MODULE = 'pkg.interfaces.db.dataframe'
def patchf(f, **kwargs):
    return Patcher(TEST_MODULE, f, **kwargs)


class TestIsDatetime(TestCase):
    def test_simple_cases(self):
        cases = (
            (
                pd.Series([TODAY, TODAY.replace(year=2020)]),
                "datetime like"
            ),
            (
                pd.date_range(start="1/1/2018", end="1/08/2018"),
                "date_range"
            ),
        )
        for df, label in cases:
            with self.subTest(label=label):
                self.assertTrue(is_datetime(df))



class TestHasRecordId(TestCase):
    def test_has_recordid(self):
        valids = [
            pd.DataFrame({"id": [1], "val": [2]}).set_index("id"),
            pd.DataFrame([1], columns=["id"]),
        ]
        for valid in valids:
            with self.subTest(valid=valid):
                self.assertTrue(has_recordid(valid))

    def test_doesnt_have_id(self):
        badcases = [
            pd.DataFrame([], columns=["idddss"]),
            pd.DataFrame({"ids": [2], "vals": [1]}).set_index("ids"),
        ]
        for bad in badcases:
            with self.subTest(bad=bad):
                self.assertFalse(has_recordid(bad))

    def test_hasid_but_notype(self):
        badcases = [
            pd.DataFrame([2.3], columns=["id"]),
            pd.DataFrame({"id": [1.0, 2.0], "vals": [1, 2]}).set_index("id"),
        ]
        for bad in badcases:
            with self.subTest(bad=bad):
                self.assertFalse(has_recordid(bad))

    def test_has_both(self):
        baddf = pd.DataFrame(dict(a=[1,2], id=[3,4])).set_index('id')
        baddf.columns = ["id"]
        self.assertFalse(has_recordid(baddf), msg=baddf)

        

class TestIsRecordLike(TestCase):

    recordcolumns = ["date", "amount", "currency", "description", "category"]
    recordid = "id"

    def test_good_columns(self):
        """Test that `df` contains record columns only returns `True`."""
        goodcolumns = [
            self.recordcolumns + [self.recordid],
            self.recordcolumns,
        ]
        for columns in goodcolumns:
            data = range(len(columns))
            df = pd.DataFrame(data).T
            df.columns = columns
            with self.subTest(column=columns):
                self.assertTrue(is_record_like(df), msg=df)

    def test_index(self):
        """Test that `df` can have an index called `id`"""
        data = range(len(self.recordcolumns) + 1)
        df = pd.DataFrame(data).T
        df.columns = self.recordcolumns + [self.recordid]
        df.set_index(self.recordid, inplace=True)
        self.assertTrue(is_record_like(df))

    def test_badcolumns(self):
        """Test that the following `df`s are not valid Record DataFrames."""
        badcolumns = [
            [],
            ["nothing", "thisisbad"],
            ["date", "currency", "almost"],
            self.recordcolumns + ["foo"],
        ]
        for columns in badcolumns:
            df = pd.DataFrame([], columns=columns)
            with self.subTest(column=columns):
                self.assertFalse(is_record_like(df))

    def test_idindex_and_idcolumn(self):
        data = range(len(self.recordcolumns) + 2)
        df = pd.DataFrame(data).T
        df.columns = self.recordcolumns + [self.recordid, "foo"]
        df.set_index(self.recordid)
        df.rename(columns={"foo": self.recordid})
        self.assertFalse(is_record_like(df), msg=df)


class TestDataFrameSanitizer(TestCase):

    category_list = ["category" + str(i) for i in range(10)]

    def test_sanitize_df(self):
        cases = [
            (
                pd.DataFrame([{
                    "date": pd.Timestamp("2024-12-31"),
                    "amount" : 65,
                    "currency" : "eur",
                    "description": "desc",
                    "category": "category2"
                }]),
                pd.DataFrame([{
                    "date": datetime.date(2024, 12, 31),
                    "amount" : 65,
                    "currency" : "EUR",
                    "description": "desc",
                    "category": "category2"
                }]),
                "coerce date and upper currency"
            ),
        ]
        for df_input, df_expected, label in cases:
            with self.subTest(label=label):
                sanitized = sanitize_df(df_input, self.category_list)
                # https://stackoverflow.com/questions/69535331/how-to-compare-2-dataframes-in-python-unittest-using-assert-methods
                self.assertTrue(df_expected.equals(sanitized))

    def test_sanitize_df_err_small(self):
        cases = [
            (
                pd.DataFrame([ ]),
                "empty dataframe"
            ),
            (
                pd.DataFrame([
                    {
                        "date" : "2024-10-12", 
                        "amount": -5,
                        "currency" : "EUR",
                        "description": "any",
                        "category" : "invalid"
                    }
                ]),
                "negative amount"
            ),
            (
                pd.DataFrame([
                    {
                        "date" : "2024-10-12", 
                        "amount": "not valid amount",
                        "currency" : "EUR",
                        "description": "any",
                        "category" : "invalid"
                    }
                ]),
                "invalid amount type"
            ),
            (
                pd.DataFrame([
                    {
                        "date" : "2024-10-12", 
                        "amount": 5,
                        "currency" : None,
                        "description": "any",
                        "category" : "invalid"
                    }
                ]),
                "missing currency"
            ),
            (
                pd.DataFrame([
                    {
                        "date" : None, 
                        "amount": 5,
                        "currency" : "EUR",
                        "description": "any",
                        "category" : "invalid"
                    }
                ]),
                "Missing date"
            ),
            (
                pd.DataFrame([
                    {
                        "date" : "2024-10-12", 
                        "amount": 5,
                        "currency" : "EUR",
                        "description": print,
                        "category" : "invalid"
                    }
                ]),
                "description not string"
            ),
            (
                pd.DataFrame([
                    {
                        "date" : "2024-10-12", 
                        "amount": 5,
                        "currency" : "EUR",
                        "description": "any desc",
                        "category" : "invalid"
                    }
                ]),
                "category not in category list"
            ),
            (
                pd.DataFrame([
                    {
                        "date" : "foobarbaz", 
                        "amount": 5,
                        "currency" : "EUR",
                        "description": "any desc",
                        "category" : "category 8"
                    }
                ]),
                "invalid date str"
            ),
            (
                pd.DataFrame([
                    {
                        "date" : "2024-10-65", 
                        "amount": 5,
                        "currency" : "EUR",
                        "description": "any desc",
                        "category" : "category 8"
                    }
                ]),
                "datetime-like but not parsable"
            ),
            (
                pd.DataFrame([
                    {
                        "date" : "foobarbaz", 
                        "amount": 5,
                        "category" : "category 8"
                    }
                ]),
                "missing cols"
            ),
        ]    
        for df, label in cases:
            with self.subTest(label=label):
                with self.assertRaises(ValueError):
                    sanitize_df(df, self.category_list)

    def test_sanitize_df_err_types(self):
        cases = [
            [],
            (),
            None,
            print,
            5,
            "not valid"
        ]
        for bad_df in cases:
            with self.subTest(input=bad_df):
                with self.assertRaises(TypeError):
                    sanitize_df(bad_df)


class TestGetDatePPrintFormat(TestCase):

    def test_has_only_days(self):
        start = "2026-01-15"
        end = "2026-01-29"
        s = pd.date_range(start, end).to_series()
        fmt = get_date_pprint_format(s)
        self.assertNotIn("%Y", fmt)
        self.assertNotIn("%B", fmt)

    def test_has_only_months(self):
        start = "2026-01-15"
        end = "2026-10-15"
        s = pd.date_range(start, end, freq='ME').to_series()
        fmt = get_date_pprint_format(s)
        self.assertNotIn("%Y", fmt)

    def test_random_date_range(self):
        start = "2012-10-15"
        end = "2026-10-15"
        s = pd.date_range(start, end, freq='YE').to_series()
        self.assertEqual(DATE_YEAR_FORMAT, get_date_pprint_format(s))


class TestDataFramePrettyPrinter(TestCase):
    
    def test_pprint_df_no_header(self):
        cases = [
            (

                pd.DataFrame({
                    "amount" : [1.11, 1.12], 
                    "description" : [
                        "long descriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescription 1",
                        "long descriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescription 2",
                    ]}),

                "+----------+------------------------------------------------------------------------------------------------------+\n"
                "|   amount | description                                                                                          |\n"
                "+==========+======================================================================================================+\n"
                "|     1.11 | long descriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescrip |\n"
                "|     1.12 | long descriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescriptiondescrip |\n"
                "+----------+------------------------------------------------------------------------------------------------------+\n",
                
                "amount description"
            ),
            (
                
                pd.DataFrame({
                    "id" : [1729, 1730],
                    "amount" : [6.54, 1.32],
                    "description" : ["short 1", "short 2"]
                }).set_index('id'),
                
                "+------+----------+---------------+\n"
                "|   id |   amount | description   |\n"
                "+======+==========+===============+\n"
                "| 1729 |     6.54 | short 1       |\n"
                "| 1730 |     1.32 | short 2       |\n"
                "+------+----------+---------------+\n",

                "id, amount, description"
            ),
        ]
        for df, df_str, label in cases:
            with self.subTest(label=label):
                with patch('sys.stdout', new_callable=io.StringIO) as mock_stdout:
                    pprint_df(df)
                    # self.maxDiff = 10000
                    self.assertEqual(
                        mock_stdout.getvalue(),
                        df_str
                    )

    def test_pprint_df_header(self):
        df = pd.DataFrame({
                    "id" : [1729, 1730],
                    "amount" : [6.54, 1.32],
                    "description" : ["short 1", "short 2"]
                }).set_index('id')
        header = "random string"
        with patch('sys.stdout', new_callable=io.StringIO) as mock_stdout:
            pprint_df(df, header)
        self.assertIn(header, mock_stdout.getvalue())

    def test_df_non_default_index_no_name(self):
        df = pd.DataFrame({"a" : [1, 2], "b" : [3, 4]}, index=list("AB"))
        with patch('sys.stdout', new_callable=io.StringIO) as mock_stdout:
            pprint_df(df)
        self.assertIn("A", mock_stdout.getvalue())

    def test_df_non_default_index_with_name(self):
        df = pd.DataFrame({"a" : [1, 2], "b" : [3, 4]})
        df.index.name = "foo"
        with patch('sys.stdout', new_callable=io.StringIO) as mock_stdout:
            pprint_df(df)
        self.assertIn("foo", mock_stdout.getvalue())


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