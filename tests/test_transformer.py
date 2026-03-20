import pandas as pd
from core.transformer import transform
from core.logger import ChangeLogger


def test_rename():
    df = pd.DataFrame({"old": [1, 2]})
    result = transform(df, rename_map={"old": "new"})
    assert "new" in result.columns


def test_drop_nulls():
    df = pd.DataFrame({"a": [1, None, 3]})
    result = transform(df, null_strategy="drop")
    assert len(result) == 2


def test_logger_records():
    df = pd.DataFrame({"x": [1, 2]})
    logger = ChangeLogger()
    transform(df, rename_map={"x": "y"}, logger=logger)
    assert any(e["operation"] == "rename_columns" for e in logger.entries())


def test_cast_columns():
    df = pd.DataFrame({"amount": ["1", "2", "3"]})
    result = transform(df, null_strategy="none", cast_map={"amount": "int64"})
    assert result["amount"].dtype == "int64"
