from datetime import datetime, time
import pytz

IST = pytz.timezone("Asia/Kolkata")


class TimeEngine:
    def __init__(self):
        self.sessions = {
            "ASIA": (time(6, 0), time(14, 0)),
            "LONDON": (time(14, 0), time(18, 30)),
            "NY": (time(18, 30), time(23, 30))
        }

        self.killzones = {
            "LONDON_OPEN": (time(14, 0), time(15, 0)),
            "NY_AM": (time(19, 30), time(21, 0)),
            "NY_PM": (time(23, 0), time(0, 30))
        }

    def evaluate(self, ts):
        ts = ts.astimezone(IST)
        now = ts.time()

        session = None
        for s, (start, end) in self.sessions.items():
            if start <= now <= end:
                session = s

        killzone = None
        for kz, (start, end) in self.killzones.items():
            if start <= now <= end:
                killzone = kz

        return {
            "session": session,
            "killzone": killzone,
            "permission": killzone is not None
        }
