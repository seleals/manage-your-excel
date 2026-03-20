import pandas as pd
from pathlib import Path


SUPPORTED_FORMATS = {"xlsx", "csv", "parquet", "json"}


def export(df: pd.DataFrame, path: str) -> None:
    ext = Path(path).suffix.lstrip(".")
    if ext not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported format: {ext}. Choose from {SUPPORTED_FORMATS}")

    if ext == "xlsx":
        df.to_excel(path, index=False)
    elif ext == "csv":
        df.to_csv(path, index=False)
    elif ext == "parquet":
        df.to_parquet(path, index=False)
    elif ext == "json":
        df.to_json(path, orient="records", indent=2)