from __future__ import annotations

import json
import os
from pathlib import Path


class State:
    LIMIT = 20

    def __init__(self) -> None:
        base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
        self.path = Path(base) / "orbit-launcher" / "state.json"
        self.data = {"recent_apps": [], "recent_files": [], "favorites": []}
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(loaded, dict):
            for key in self.data:
                value = loaded.get(key)
                if isinstance(value, list):
                    self.data[key] = [str(item) for item in value]

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(self.data), encoding="utf-8")
            temporary.replace(self.path)
        except OSError:
            pass

    def push_recent(self, key: str, value: str) -> None:
        items = self.data[key]
        if value in items:
            items.remove(value)
        items.insert(0, value)
        del items[self.LIMIT:]
        self.save()

    def toggle_favorite(self, app_id: str) -> bool:
        favorites = self.data["favorites"]
        if app_id in favorites:
            favorites.remove(app_id)
            added = False
        else:
            favorites.append(app_id)
            added = True
        self.save()
        return added
