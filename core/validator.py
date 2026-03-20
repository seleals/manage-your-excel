import pandas as pd
import pandera.pandas as pa


def validate(df: pd.DataFrame, schema: pa.DataFrameSchema) -> pd.DataFrame:
    return schema.validate(df)