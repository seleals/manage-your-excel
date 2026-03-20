from typing import Optional, Union
import pandas as pd


def read_excel(
    file,
    sheet_name: str = 0,
    header: int = 0,
    skiprows: int = 0,
    usecols=None,
    nrows: Optional[int] = None,
) -> pd.DataFrame:
    return pd.read_excel(
        file,
        sheet_name=sheet_name,
        header=header,
        skiprows=range(1, skiprows + 1) if skiprows else None,
        usecols=usecols,
        nrows=nrows,
    )