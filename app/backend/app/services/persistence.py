"""File-based persistence layer for Repository (JSON files in data/)."""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from pydantic import BaseModel

logger = logging.getLogger(__name__)


def _data_dir() -> Path:
    """Return path to data directory (app/data/)."""
    # backend/app/services/persistence.py -> backend -> app
    p = Path(__file__).resolve().parent.parent.parent.parent / "data"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _json_default(o: Any) -> Any:
    if isinstance(o, datetime):
        return o.isoformat()
    if isinstance(o, BaseModel):
        return o.model_dump(mode="json")
    raise TypeError(f"Object of type {type(o)} is not JSON serializable")


def save_collection(name: str, items: Dict[str, BaseModel]) -> None:
    """Save a dict of pydantic models to data/{name}.json."""
    try:
        path = _data_dir() / f"{name}.json"
        payload = {k: v.model_dump(mode="json") for k, v in items.items()}
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default),
            encoding="utf-8",
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("persistence save failed for %s: %s", name, exc)


def load_collection(name: str, model_cls: type) -> Dict[str, BaseModel]:
    """Load a dict of pydantic models from data/{name}.json."""
    path = _data_dir() / f"{name}.json"
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return {k: model_cls.model_validate(v) for k, v in raw.items()}
    except Exception as exc:  # noqa: BLE001
        logger.warning("persistence load failed for %s: %s", name, exc)
        return {}
