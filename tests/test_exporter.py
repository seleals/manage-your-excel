import pytest
import pandas as pd
from pathlib import Path
from core.exporter import export


@pytest.fixture()
def sample_df():
    return pd.DataFrame({"id": [1, 2, 3], "value": [1.1, 2.2, 3.3]})


def test_export_csv(tmp_path, sample_df):
    path = str(tmp_path / "out.csv")
    export(sample_df, path)
    result = pd.read_csv(path)
    assert list(result.columns) == ["id", "value"]
    assert len(result) == 3


def test_export_xlsx(tmp_path, sample_df):
    path = str(tmp_path / "out.xlsx")
    export(sample_df, path)
    result = pd.read_excel(path)
    assert list(result.columns) == ["id", "value"]
    assert len(result) == 3


def test_export_parquet(tmp_path, sample_df):
    path = str(tmp_path / "out.parquet")
    export(sample_df, path)
    result = pd.read_parquet(path)
    assert list(result.columns) == ["id", "value"]
    assert len(result) == 3


def test_export_json(tmp_path, sample_df):
    path = str(tmp_path / "out.json")
    export(sample_df, path)
    result = pd.read_json(path)
    assert list(result.columns) == ["id", "value"]
    assert len(result) == 3


def test_export_unsupported_raises(tmp_path, sample_df):
    with pytest.raises(ValueError, match="Unsupported"):
        export(sample_df, str(tmp_path / "out.txt"))
