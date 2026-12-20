"""Local JSON spend ledger so the monthly cap survives across runs."""

import json
import os
from decimal import Decimal
from pathlib import Path

DEFAULT_LEDGER_PATH = Path(
    os.environ.get("LEAD_ENGINE_PANEL_LEDGER", Path.home() / ".lead_engine" / "panel_spend.json")
)


class JsonSpendLedger:
    def __init__(self, path: Path = DEFAULT_LEDGER_PATH) -> None:
        self._path = path

    def _load(self) -> dict[str, str]:
        if not self._path.exists():
            return {}
        data = json.loads(self._path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"Spend ledger is not a JSON object: {self._path}")
        return {str(k): str(v) for k, v in data.items()}

    def spent(self, month: str) -> Decimal:
        return Decimal(self._load().get(month, "0"))

    def record(self, month: str, amount: Decimal) -> None:
        data = self._load()
        data[month] = str(Decimal(data.get(month, "0")) + amount)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
        tmp.replace(self._path)
