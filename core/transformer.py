from typing import Optional, Dict, List
import pandas as pd
from core.logger import ChangeLogger


def transform(
    df: pd.DataFrame,
    rename_map: Optional[Dict[str, str]] = None,
    null_strategy: str = "drop",
    fill_value=None,
    cast_map: Optional[Dict[str, str]] = None,
    logger: Optional[ChangeLogger] = None,
) -> pd.DataFrame:
    original_len = len(df)

    if rename_map:
        df = df.rename(columns=rename_map)
        if logger:
            logger.log("rename_columns", {"mapping": rename_map})

    if null_strategy == "drop":
        df = df.dropna()
    elif null_strategy == "fill" and fill_value is not None:
        df = df.fillna(fill_value)

    if logger:
        logger.log("handle_nulls", {
            "strategy": null_strategy,
            "rows_before": original_len,
            "rows_after": len(df),
        })

    if cast_map:
        cast_results: dict[str, str] = {}
        for col, dtype in cast_map.items():
            if col not in df.columns:
                continue
            try:
                df[col] = df[col].astype(dtype)
                cast_results[col] = dtype
            except (ValueError, TypeError) as exc:
                cast_results[col] = f"error: {exc}"
        if logger:
            logger.log("cast_columns", {"results": cast_results})

    return df


def melt_df(
    df: pd.DataFrame,
    id_vars: List[str],
    value_vars: Optional[List[str]] = None,
    var_name: str = "variable",
    value_name: str = "value",
    logger: Optional[ChangeLogger] = None,
) -> pd.DataFrame:
    """Unpivot (wide -> long). id_vars stay as identifier columns."""
    result = pd.melt(
        df,
        id_vars=id_vars,
        value_vars=value_vars if value_vars else None,
        var_name=var_name,
        value_name=value_name,
    )
    if logger:
        logger.log("melt", {
            "id_vars": id_vars,
            "value_vars": value_vars or "all remaining",
            "var_name": var_name,
            "value_name": value_name,
            "rows_before": len(df),
            "rows_after": len(result),
        })
    return result


def pivot_df(
    df: pd.DataFrame,
    index: str,
    columns: str,
    values: str,
    aggfunc: str = "first",
    logger: Optional[ChangeLogger] = None,
) -> pd.DataFrame:
    """Pivot (long -> wide). Uses pivot_table to handle duplicate entries."""
    agg_map = {"first": "first", "sum": "sum", "mean": "mean", "count": "count"}
    result = df.pivot_table(
        index=index,
        columns=columns,
        values=values,
        aggfunc=agg_map.get(aggfunc, "first"),
    ).reset_index()
    result.columns.name = None
    if logger:
        logger.log("pivot", {
            "index": index,
            "columns": columns,
            "values": values,
            "aggfunc": aggfunc,
            "shape_after": list(result.shape),
        })
    return result


def transpose_df(
    df: pd.DataFrame,
    header_col: Optional[str] = None,
    logger: Optional[ChangeLogger] = None,
) -> pd.DataFrame:
    """Transpose rows and columns. Optionally use a column as the new header."""
    work = df.set_index(header_col) if (header_col and header_col in df.columns) else df
    result = work.T.reset_index()
    result.columns = [str(c) for c in result.columns]
    if logger:
        logger.log("transpose", {"header_col": header_col, "shape_after": list(result.shape)})
    return result


def replace_values(
    df: pd.DataFrame,
    col: str,
    mapping: Dict[str, str],
    logger: Optional[ChangeLogger] = None,
) -> pd.DataFrame:
    """Replace specific values in a column. Useful for correcting typos."""
    if col not in df.columns or not mapping:
        return df
    df = df.copy()
    df[col] = df[col].replace(mapping)
    if logger:
        logger.log("replace_values", {"column": col, "mapping": mapping})
    return df
