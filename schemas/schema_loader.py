"""
Dynamic schema loader.
Discovers all pa.DataFrameSchema instances exported from modules in this package.
Returns a dict mapping display_name -> schema, ready for st.selectbox.
"""
import importlib
import pkgutil
from pathlib import Path
import pandera.pandas as pa


def list_schemas() -> dict[str, pa.DataFrameSchema]:
    schemas: dict[str, pa.DataFrameSchema] = {}
    package_dir = Path(__file__).parent

    for module_info in pkgutil.iter_modules([str(package_dir)]):
        if module_info.name == "schema_loader":
            continue
        try:
            mod = importlib.import_module(f"schemas.{module_info.name}")
        except Exception:
            continue
        for attr_name in dir(mod):
            obj = getattr(mod, attr_name)
            if isinstance(obj, pa.DataFrameSchema):
                display_name = f"{module_info.name}.{attr_name}"
                schemas[display_name] = obj

    return schemas
