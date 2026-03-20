"""
Manage Your Excel - Streamlit entry point.

Multi-step ETL flow:
  1. Load     - upload + range parameters
  2. Map      - rename / skip columns
  3. Tidy     - melt, pivot, transpose
  4. Clean    - null strategy + type casting + value correction
  5. Validate - Pandera schema check
  6. Log      - change log viewer
  7. Export   - download in chosen format
"""
import io
import json
import sys
from pathlib import Path
from typing import Optional, Dict

# Ensure project root is on sys.path regardless of how Streamlit is invoked.
# Streamlit adds the script's directory (app/) but not the project root.
_PROJECT_ROOT = str(Path(__file__).parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import pandas as pd
import streamlit as st

from core.exporter import export
from core.logger import ChangeLogger
from core.reader import read_excel
from core.transformer import transform, melt_df, pivot_df, transpose_df, replace_values
from core.validator import validate
from schemas.schema_loader import list_schemas

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Manage Your Excel",
    layout="wide",
    initial_sidebar_state="collapsed",
)

STEPS = ["Load", "Map columns", "Tidy", "Clean", "Validate", "Change log", "Export"]
DTYPES = ["(keep)", "str", "int64", "float64", "bool", "datetime64[ns]"]
PREVIEW_ROWS = 50


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _init_state():
    defaults = {
        "step": 0,
        "df_raw": None,
        "df_mapped": None,
        "df_tidy": None,
        "df_clean": None,
        "df_validated": None,
        "rename_map": {},
        "skip_cols": [],
        "tidy_op": "none",
        "cast_map": {},
        "null_strategy": "drop",
        "fill_value": "",
        "logger": ChangeLogger(),
        "validation_errors": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _step_nav():
    """Render progress bar and Back button."""
    current = st.session_state["step"]
    st.progress((current) / (len(STEPS) - 1), text=f"Step {current + 1}/{len(STEPS)}: {STEPS[current]}")
    cols = st.columns([1, 8])
    with cols[0]:
        if current > 0 and st.button("Back", use_container_width=True):
            st.session_state["step"] -= 1
            st.rerun()


def _preview(df: Optional[pd.DataFrame], label: str = "Preview"):
    """Render a compact dataframe preview."""
    if df is None or df.empty:
        st.caption("No data yet.")
        return
    n_rows, n_cols = df.shape
    st.caption(f"{label} — {n_rows} rows x {n_cols} cols (showing first {min(PREVIEW_ROWS, n_rows)})")
    st.dataframe(df.head(PREVIEW_ROWS), width="stretch")


def _get_df(*keys: str) -> Optional[pd.DataFrame]:
    """Return the first non-None DataFrame found in session_state for the given keys."""
    for key in keys:
        val = st.session_state.get(key)
        if val is not None:
            return val
    return None


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------
def step_load():
    _step_nav()
    st.header("Step 1 — Load")
    left, right = st.columns([2, 1])

    with left:
        uploaded = st.file_uploader("Upload an Excel file", type=["xlsx", "xls"])
        if uploaded:
            with st.expander("Range parameters", expanded=False):
                sheet = st.text_input("Sheet name (leave blank for first sheet)", value="")
                header_row = st.number_input("Header row (0-indexed)", value=0, min_value=0, step=1)
                skip_rows = st.number_input("Rows to skip after header", value=0, min_value=0, step=1)
                usecols_input = st.text_input("Columns to load (e.g. A:D or col1,col2 — leave blank for all)", value="")
                nrows_input = st.number_input("Max rows to load (0 = all)", value=0, min_value=0, step=1)

            if st.button("Load file", type="primary"):
                sheet_name = sheet.strip() or 0
                usecols = usecols_input.strip() or None
                nrows = int(nrows_input) if nrows_input > 0 else None
                try:
                    df = read_excel(
                        uploaded,
                        sheet_name=sheet_name,
                        header=int(header_row),
                        skiprows=int(skip_rows),
                        usecols=usecols,
                        nrows=nrows,
                    )
                    st.session_state["df_raw"] = df
                    st.session_state["df_mapped"] = None
                    st.session_state["df_clean"] = None
                    st.session_state["df_validated"] = None
                    st.session_state["logger"] = ChangeLogger()
                    st.session_state["logger"].log("load", {
                        "filename": uploaded.name,
                        "sheet": str(sheet_name),
                        "rows": len(df),
                        "cols": len(df.columns),
                    })
                    st.success(f"Loaded {len(df)} rows x {len(df.columns)} columns")
                except Exception as exc:
                    st.error(f"Error loading file: {exc}")

    with right:
        _preview(st.session_state.get("df_raw"), "Raw data")

    if st.session_state.get("df_raw") is not None:
        if st.button("Next: Map columns", type="primary"):
            st.session_state["step"] = 1
            st.rerun()


def step_map():
    _step_nav()
    st.header("Step 2 — Map columns")
    df = st.session_state["df_raw"]
    left, right = st.columns([2, 1])

    rename_map = {}
    skip_cols = []
    with left:
        st.caption("Set a new name for each column. Check 'Skip' to exclude it from the output.")
        for col in df.columns:
            col_name, col_skip = st.columns([3, 1])
            with col_name:
                new_name = st.text_input(f"`{col}`", value=str(col), key=f"rename_{col}")
                if new_name.strip() and new_name.strip() != str(col):
                    rename_map[col] = new_name.strip()
            with col_skip:
                st.write("")
                st.write("")
                if st.checkbox("Skip", key=f"skip_{col}"):
                    skip_cols.append(col)

    # Live preview - apply rename and skip non-destructively
    preview_df = df.copy()
    if skip_cols:
        preview_df = preview_df.drop(columns=skip_cols)
    if rename_map:
        preview_df = preview_df.rename(columns=rename_map)

    with right:
        if skip_cols:
            st.caption(f"Skipping {len(skip_cols)} column(s): {', '.join(skip_cols)}")
        _preview(preview_df, "After renaming")

    if st.button("Apply renaming", type="primary"):
        st.session_state["rename_map"] = rename_map
        st.session_state["skip_cols"] = skip_cols
        st.session_state["df_mapped"] = preview_df.copy()
        log_detail: dict = {}
        if rename_map:
            log_detail["mapping"] = rename_map
        if skip_cols:
            log_detail["skipped"] = skip_cols
        if log_detail:
            st.session_state["logger"].log("rename_columns", log_detail)
        st.session_state["step"] = 2
        st.rerun()


def step_tidy():
    _step_nav()
    st.header("Step 3 — Tidy: reshape the data")
    df = _get_df("df_mapped", "df_raw")
    left, right = st.columns([2, 1])
    cols_list = list(df.columns)

    with left:
        op = st.radio(
            "Reshape operation",
            options=["none", "melt", "pivot", "transpose"],
            format_func=lambda x: {
                "none": "None — skip this step",
                "melt": "Melt (wide → long / unpivot)",
                "pivot": "Pivot (long → wide)",
                "transpose": "Transpose (flip rows and columns)",
            }[x],
            horizontal=True,
            key="tidy_op_radio",
        )

        params: dict = {}

        if op == "melt":
            id_vars = st.multiselect("Identifier columns (id_vars)", options=cols_list, key="melt_id_vars")
            value_vars = st.multiselect(
                "Columns to unpivot (leave empty for all remaining)",
                options=[c for c in cols_list if c not in id_vars],
                key="melt_value_vars",
            )
            var_name = st.text_input("Name for the variable column", value="variable", key="melt_var_name")
            value_name = st.text_input("Name for the value column", value="value", key="melt_value_name")
            params = {"id_vars": id_vars, "value_vars": value_vars or None, "var_name": var_name, "value_name": value_name}

        elif op == "pivot":
            idx_col = st.selectbox("Index column", options=cols_list, key="pivot_index")
            col_col = st.selectbox("Column to spread as headers", options=[c for c in cols_list if c != idx_col], key="pivot_cols")
            val_col = st.selectbox("Values column", options=[c for c in cols_list if c not in (idx_col, col_col)], key="pivot_vals")
            agg = st.selectbox("Aggregation (for duplicate entries)", options=["first", "sum", "mean", "count"], key="pivot_agg")
            params = {"index": idx_col, "columns": col_col, "values": val_col, "aggfunc": agg}

        elif op == "transpose":
            header_col = st.selectbox(
                "Column to use as new header (optional)",
                options=[""] + cols_list,
                key="transpose_header",
            )
            params = {"header_col": header_col or None}

    # Live preview
    preview_df = df.copy()
    try:
        if op == "melt" and params.get("id_vars"):
            preview_df = melt_df(df, **params)
        elif op == "pivot" and params.get("index"):
            preview_df = pivot_df(df, **params)
        elif op == "transpose":
            preview_df = transpose_df(df, **params)
    except Exception as exc:
        with right:
            st.error(f"Preview error: {exc}")
        preview_df = df

    with right:
        _preview(preview_df, "After reshaping")

    col_skip_tidy, col_apply_tidy = st.columns(2)
    with col_skip_tidy:
        if st.button("Skip (keep as-is)", use_container_width=True):
            st.session_state["tidy_op"] = "none"
            st.session_state["df_tidy"] = df.copy()
            st.session_state["step"] = 3
            st.rerun()
    with col_apply_tidy:
        if st.button("Apply reshape", type="primary", use_container_width=True):
            try:
                if op == "melt":
                    result = melt_df(df, logger=st.session_state["logger"], **params)
                elif op == "pivot":
                    result = pivot_df(df, logger=st.session_state["logger"], **params)
                elif op == "transpose":
                    result = transpose_df(df, logger=st.session_state["logger"], **params)
                else:
                    result = df.copy()
                st.session_state["tidy_op"] = op
                st.session_state["df_tidy"] = result
                st.session_state["step"] = 3
                st.rerun()
            except Exception as exc:
                st.error(f"Reshape error: {exc}")

def step_clean():
    _step_nav()
    st.header("Step 4 — Clean: nulls, casting, value correction")
    df = _get_df("df_tidy", "df_mapped", "df_raw")
    left, right = st.columns([2, 1])

    with left:
        st.subheader("Null strategy")
        null_strategy = st.radio(
            "How to handle null values?",
            options=["drop", "fill", "none"],
            index=["drop", "fill", "none"].index(st.session_state["null_strategy"]),
            horizontal=True,
        )
        fill_value_raw = ""
        if null_strategy == "fill":
            fill_value_raw = st.text_input("Fill value", value=st.session_state["fill_value"])

        st.subheader("Type casting (per column)")
        cast_map: dict[str, str] = {}
        for col in df.columns:
            chosen = st.selectbox(f"`{col}`", options=DTYPES, key=f"cast_{col}")
            if chosen != "(keep)":
                cast_map[col] = chosen

        st.subheader("Value correction")
        vc_col = st.selectbox(
            "Select a column to inspect and correct values",
            options=[""] + list(df.columns),
            key="vc_col",
        )
        vc_map: Dict[str, str] = {}
        if vc_col:
            unique_vals = df[vc_col].dropna().unique()
            counts = df[vc_col].value_counts()
            st.caption(f"{len(unique_vals)} unique values in `{vc_col}`")
            for val in sorted(unique_vals, key=lambda v: -counts.get(v, 0)):
                freq = counts.get(val, 0)
                replacement = st.text_input(
                    f"`{val}` ({freq}x)",
                    value="",
                    placeholder="leave blank to keep",
                    key=f"vc_{vc_col}_{val}",
                )
                if replacement.strip():
                    vc_map[val] = replacement.strip()

    # Live preview - apply non-destructively
    fill_value = fill_value_raw if null_strategy == "fill" else None
    _preview_df = df.copy()
    if null_strategy == "drop":
        _preview_df = _preview_df.dropna()
    elif null_strategy == "fill" and fill_value is not None:
        _preview_df = _preview_df.fillna(fill_value)
    if vc_col and vc_map:
        _preview_df[vc_col] = _preview_df[vc_col].replace(vc_map)
    for col, dtype in cast_map.items():
        if col in _preview_df.columns:
            try:
                _preview_df[col] = _preview_df[col].astype(dtype)
            except Exception:
                pass

    with right:
        _preview(_preview_df, "After cleaning")
        if null_strategy == "drop":
            dropped = len(df) - len(_preview_df)
            if dropped:
                st.warning(f"{dropped} rows will be dropped.")
        if vc_col and vc_map:
            st.info(f"{len(vc_map)} value(s) will be replaced in `{vc_col}`.")

    if st.button("Apply cleaning", type="primary"):
        work = df.copy()
        # Value replacement first so casting sees corrected data
        if vc_col and vc_map:
            work = replace_values(work, vc_col, vc_map, logger=st.session_state["logger"])
        cleaned = transform(
            work,
            null_strategy=null_strategy,
            fill_value=fill_value,
            cast_map=cast_map if cast_map else None,
            logger=st.session_state["logger"],
        )
        st.session_state["null_strategy"] = null_strategy
        st.session_state["fill_value"] = fill_value_raw
        st.session_state["cast_map"] = cast_map
        st.session_state["df_clean"] = cleaned
        st.session_state["step"] = 4
        st.rerun()


def step_validate():
    _step_nav()
    st.header("Step 4 — Validate with Pandera schema")
    df = st.session_state["df_clean"]
    left, right = st.columns([2, 1])

    schemas = list_schemas()

    with left:
        if not schemas:
            st.info("No schemas found in `schemas/`. Add a `pa.DataFrameSchema` to that package to use this step.")
            skip = True
        else:
            schema_name = st.selectbox("Select schema", options=list(schemas.keys()))
            skip = False

        col_skip, col_apply = st.columns(2)
        with col_skip:
            if st.button("Skip validation", use_container_width=True):
                st.session_state["df_validated"] = df
                st.session_state["validation_errors"] = None
                st.session_state["step"] = 5
                st.rerun()

        if not skip:
            with col_apply:
                if st.button("Run validation", type="primary", use_container_width=True):
                    try:
                        validated = validate(df, schemas[schema_name])
                        st.session_state["df_validated"] = validated
                        st.session_state["validation_errors"] = None
                        st.session_state["logger"].log("validate", {"schema": schema_name, "status": "ok"})
                        st.success("Validation passed.")
                        st.session_state["step"] = 5
                        st.rerun()
                    except Exception as exc:
                        st.session_state["validation_errors"] = str(exc)
                        st.session_state["logger"].log("validate", {"schema": schema_name, "status": "error"})

    with right:
        errors = st.session_state.get("validation_errors")
        if errors:
            st.error("Validation errors")
            st.code(errors, language="text")
        else:
            _preview(df, "Data to validate")


def step_log():
    _step_nav()
    st.header("Step 5 — Change log")
    logger: ChangeLogger = st.session_state["logger"]
    left, right = st.columns([2, 1])

    log_df = logger.to_dataframe()

    with left:
        if log_df.empty:
            st.info("No operations recorded yet.")
        else:
            st.dataframe(log_df, use_container_width=True)

        col_json, col_csv = st.columns(2)
        buf_json = io.StringIO()
        buf_json.write(json.dumps(logger.entries(), indent=2))
        with col_json:
            st.download_button(
                "Download as JSON",
                data=buf_json.getvalue(),
                file_name="change_log.json",
                mime="application/json",
                use_container_width=True,
            )
        buf_csv = io.StringIO()
        log_df.to_csv(buf_csv, index=False)
        with col_csv:
            st.download_button(
                "Download as CSV",
                data=buf_csv.getvalue(),
                file_name="change_log.csv",
                mime="text/csv",
                use_container_width=True,
            )

    with right:
        df_final = _get_df("df_validated", "df_clean", "df_mapped", "df_raw")
        _preview(df_final, "Current data state")

    if st.button("Next: Export", type="primary"):
        st.session_state["step"] = 6
        st.rerun()


def step_export():
    _step_nav()
    st.header("Step 6 — Export")
    df = _get_df("df_validated", "df_clean", "df_mapped", "df_raw")
    left, right = st.columns([2, 1])

    with left:
        fmt = st.radio("Output format", options=["csv", "xlsx", "parquet", "json"], horizontal=True)

        mime_map = {
            "csv": "text/csv",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "parquet": "application/octet-stream",
            "json": "application/json",
        }

        buf = io.BytesIO()
        try:
            if fmt == "csv":
                csv_str = df.to_csv(index=False)
                st.download_button(
                    label=f"Download result.{fmt}",
                    data=csv_str.encode("utf-8"),
                    file_name=f"result.{fmt}",
                    mime=mime_map[fmt],
                    type="primary",
                    use_container_width=True,
                )
            elif fmt == "xlsx":
                df.to_excel(buf, index=False, engine="openpyxl")
                st.download_button(
                    label=f"Download result.{fmt}",
                    data=buf.getvalue(),
                    file_name=f"result.{fmt}",
                    mime=mime_map[fmt],
                    type="primary",
                    use_container_width=True,
                )
            elif fmt == "parquet":
                df.to_parquet(buf, index=False)
                st.download_button(
                    label=f"Download result.{fmt}",
                    data=buf.getvalue(),
                    file_name=f"result.{fmt}",
                    mime=mime_map[fmt],
                    type="primary",
                    use_container_width=True,
                )
            elif fmt == "json":
                json_str = df.to_json(orient="records", indent=2)
                st.download_button(
                    label=f"Download result.{fmt}",
                    data=json_str.encode("utf-8"),
                    file_name=f"result.{fmt}",
                    mime=mime_map[fmt],
                    type="primary",
                    use_container_width=True,
                )
            st.session_state["logger"].log("export", {"format": fmt, "rows": len(df)})
        except Exception as exc:
            st.error(f"Export error: {exc}")

        if st.button("Start over", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

    with right:
        _preview(df, "Final data")


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
_init_state()

st.title("Manage Your Excel")
st.caption("Surgical ETL for Excel files — load, map, clean, validate, and export.")
st.divider()

step = st.session_state["step"]
if step == 0:
    step_load()
elif step == 1:
    step_map()
elif step == 2:
    step_tidy()
elif step == 3:
    step_clean()
elif step == 4:
    step_validate()
elif step == 5:
    step_log()
elif step == 6:
    step_export()
