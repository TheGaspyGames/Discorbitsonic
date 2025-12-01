"""Config loading and runtime updates for the Python bot."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict


DEFAULT_CONFIG_PATH = "/data/data/com.termux/files/home/discorbitsonic/config.json"


class ConfigManager:
    """Simple configuration helper compatible with the previous JS layout."""

    def __init__(self, path: str | os.PathLike[str] | None = None) -> None:
        self.config_path = Path(path or os.environ.get("DISCORBITS_CONFIG", DEFAULT_CONFIG_PATH))
        if not self.config_path.exists():
            # Fall back to repository config.json when the Termux path is unavailable.
            repo_fallback = Path(__file__).resolve().parent.parent / "config.json"
            self.config_path = repo_fallback
        self._runtime = self._load()

    def _load(self) -> Dict[str, Any]:
        with self.config_path.open("r", encoding="utf-8") as fp:
            return json.load(fp)

    def reload(self) -> None:
        self._runtime = self._load()

    def get(self, key: str, default: Any | None = None) -> Any:
        return self._runtime.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._runtime[key] = value
        self._persist()

    def update(self, updates: Dict[str, Any]) -> None:
        self._runtime.update(updates)
        self._persist()

    def _persist(self) -> None:
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with self.config_path.open("w", encoding="utf-8") as fp:
                json.dump(self._runtime, fp, indent=2, ensure_ascii=False)
        except OSError:
            # If persisting fails (e.g., read-only path), keep runtime changes only.
            pass

    def is_authorized(self, user_id: int | str) -> bool:
        return str(user_id) in {str(x) for x in self._runtime.get("AUTHORIZED_USER_IDS", [])}

    def is_dm_excluded(self, user_id: int | str) -> bool:
        excluded = self._runtime.get("DM_EXCLUDED_USER_ID")
        return excluded is not None and str(user_id) == str(excluded)


config_manager = ConfigManager()
