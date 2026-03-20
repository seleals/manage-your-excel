import pandas as pd
import pytest
from io import BytesIO
from core.reader import read_excel


def make_excel(data: dict) -> BytesIO:
    buf = BytesIO()
    pd.DataFrame(data).to_excel(buf, index=False)
    buf.seek(0)
    return buf


def test_read_basic():
    data = {"a": [1, 2], "b": ["x", "y"]}
    df = read_excel(make_excel(data))
    assert list(df.columns) == ["a", "b"]
    assert len(df) == 2