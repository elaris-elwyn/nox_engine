import json
from datetime import datetime


class DecisionLogger:
    def __init__(self, file="nox_log.json"):
        self.file = file
        self.logs = []

    def log(self, snapshot):
        self.logs.append(snapshot)

    def save(self):
        """Save all logs to file"""
        with open(self.file, "w") as f:
            json.dump(self.logs, f, indent=2, default=self._json_serializer)
        print(f"Saved {len(self.logs)} decision snapshots to {self.file}")

    def _json_serializer(self, obj):
        """Handle non-JSON-serializable objects"""
        if isinstance(obj, datetime):
            return obj.isoformat()
        raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")
