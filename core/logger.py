import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd


class ChangeLogger:
    def __init__(self):
        self._log: list[dict] = []

    def log(self, operation: str, details: dict) -> None:
        self._log.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "operation": operation,
            "details": details,
        })

    def to_json(self, path: str) -> None:
        Path(path).write_text(json.dumps(self._log, indent=2))

    def to_csv(self, path: str) -> None:
        import csv
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["timestamp", "operation", "details"])
            writer.writeheader()
            for entry in self._log:
                writer.writerow({**entry, "details": json.dumps(entry["details"])})

    def entries(self) -> list[dict]:
        return self._log

    def to_dataframe(self) -> "pd.DataFrame":
        import pandas as pd
        import json

        rows = []
        for entry in self._log:
            rows.append({
                "timestamp": entry["timestamp"],
                "operation": entry["operation"],
                "details": json.dumps(entry["details"]),
            })
        return pd.DataFrame(rows)