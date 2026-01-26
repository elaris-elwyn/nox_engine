import json


class DecisionLogger:
    def __init__(self, file="nox_log.json"):
        self.file = file
        self.logs = []

    def log(self, snapshot):
        self.logs.append(snapshot)

    def save(self):
        """Save all logs to file"""
        with open(self.file, "w") as f:
            json.dump(self.logs, f, indent=2)
        print(f"Saved {len(self.logs)} decision snapshots to {self.file}")
