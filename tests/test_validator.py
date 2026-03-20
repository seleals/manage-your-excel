import pandas as pd
import pytest
import pandera.pandas as pa
from core.validator import validate


schema = pa.DataFrameSchema({"id": pa.Column(int, pa.Check.greater_than(0))})


def test_valid():
    df = pd.DataFrame({"id": [1, 2, 3]})
    result = validate(df, schema)
    assert len(result) == 3


def test_invalid():
    df = pd.DataFrame({"id": [-1, 2]})
    with pytest.raises(pa.errors.SchemaError):
        validate(df, schema)