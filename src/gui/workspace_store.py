"""Small JSON side-car that keeps what the backend does not store:
the workspace-wide activity log, display order of facts/defaults, notes,
the Python source of interpretation editors and the current theory."""
import json
import os
import tempfile
import uuid
from datetime import datetime

MAX_ACTIVITY = 2000


class WorkspaceStore:
    def __init__(self, path):
        self.path = path
        self.data = {"version": 1, "current": None, "run_counter": 0,
                     "activity": [], "theories": {}}
        self._load()

    def _load(self):
        if not os.path.isfile(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as file:
                loaded = json.load(file)
            if isinstance(loaded, dict):
                self.data.update(loaded)
        except (OSError, json.JSONDecodeError):
            # A damaged side-car must never stop the app: start fresh.
            pass

    def save(self):
        folder = os.path.dirname(self.path)
        os.makedirs(folder, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(self.data, file, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            if os.path.exists(tmp):
                os.remove(tmp)

    # ---- per theory metadata
    def meta(self, theory_id):
        entry = self.data["theories"].setdefault(theory_id, {})
        entry.setdefault("file", None)
        entry.setdefault("fact_order", [])
        entry.setdefault("default_order", [])
        entry.setdefault("notes", {})
        entry.setdefault("edited_at", datetime.now().isoformat())
        entry.setdefault("interps", {})
        return entry

    def forget(self, theory_id):
        self.data["theories"].pop(theory_id, None)
        if self.data.get("current") == theory_id:
            self.data["current"] = None

    # ---- activity
    def log(self, event_type, theory_id, theory_name, detail="", tone="gray"):
        event = {"id": str(uuid.uuid4()), "ts": datetime.now().isoformat(),
                 "type": event_type, "theory_id": theory_id,
                 "theory": theory_name, "detail": detail, "tone": tone}
        self.data["activity"].append(event)
        if len(self.data["activity"]) > MAX_ACTIVITY:
            self.data["activity"] = self.data["activity"][-MAX_ACTIVITY:]
        return event

    def next_run(self):
        self.data["run_counter"] = int(self.data.get("run_counter", 0)) + 1
        return self.data["run_counter"]
