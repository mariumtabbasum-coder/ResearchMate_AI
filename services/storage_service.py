import json, threading
from pathlib import Path
from datetime import datetime, timezone

_lock = threading.RLock()

class Storage:
    defaults = {
        "documents": [], "collections": [], "chats": [], "messages": [],
        "findings": [], "reports": [], "saved": [], "actions": []
    }

    @classmethod
    def ensure_files(cls, data_dir):
        Path(data_dir).mkdir(parents=True, exist_ok=True)
        for name, default in cls.defaults.items():
            path = Path(data_dir) / f"{name}.json"
            if not path.exists():
                path.write_text(json.dumps(default, indent=2), encoding="utf-8")

    @classmethod
    def all(cls, data_dir, name):
        path = Path(data_dir) / f"{name}.json"
        with _lock:
            if not path.exists():
                return []
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                return []

    @classmethod
    def save_all(cls, data_dir, name, items):
        path = Path(data_dir) / f"{name}.json"
        with _lock:
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(path)

    @classmethod
    def add(cls, data_dir, name, item):
        items = cls.all(data_dir, name)
        items.insert(0, item)
        cls.save_all(data_dir, name, items)
        return item

def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
