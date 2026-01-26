from datetime import datetime, time
import pytz


class TimeEngine:
    """
    Time-based trading permission engine.
    
    Supports multiple timezone modes:
        - IST (default): For Indian traders viewing US markets
        - UTC: For universal time reference
        - ET: For direct US Eastern Time
    
    Killzones (in ET - US Eastern Time):
        - ASIA_OPEN: 8:00 PM - 10:00 PM ET (previous day)
        - LONDON_OPEN: 2:00 AM - 5:00 AM ET
        - NY_AM: 9:30 AM - 11:00 AM ET (most important)
        - NY_LUNCH: 12:00 PM - 1:00 PM ET (avoid)
        - NY_PM: 1:30 PM - 3:00 PM ET
    """
    
    def __init__(self, timezone_mode="UTC"):
        """
        Initialize TimeEngine.
        
        Args:
            timezone_mode: "IST", "UTC", or "ET"
        """
        self.timezone_mode = timezone_mode
        
        if timezone_mode == "IST":
            self.tz = pytz.timezone("Asia/Kolkata")
            # IST is UTC+5:30, ET is UTC-5 (or UTC-4 DST)
            # So NY 9:30 AM ET = 8:00 PM IST (same day in winter)
            self.sessions = {
                "ASIA": (time(6, 0), time(14, 0)),
                "LONDON": (time(12, 30), time(18, 30)),
                "NY": (time(18, 30), time(2, 0))  # Crosses midnight
            }
            self.killzones = {
                "LONDON_OPEN": (time(12, 30), time(15, 0)),
                "NY_AM": (time(19, 0), time(21, 30)),      # 9:30-11:00 AM ET
                "NY_PM": (time(23, 0), time(1, 30))        # 1:30-3:00 PM ET
            }
        elif timezone_mode == "ET":
            self.tz = pytz.timezone("America/New_York")
            self.sessions = {
                "ASIA": (time(20, 0), time(2, 0)),         # 8 PM - 2 AM ET
                "LONDON": (time(2, 0), time(8, 0)),        # 2 AM - 8 AM ET
                "NY": (time(8, 0), time(17, 0))            # 8 AM - 5 PM ET
            }
            self.killzones = {
                "LONDON_OPEN": (time(2, 0), time(5, 0)),   # 2-5 AM ET
                "NY_AM": (time(9, 30), time(11, 0)),       # 9:30-11 AM ET (PRIME)
                "NY_LUNCH": (time(12, 0), time(13, 0)),    # 12-1 PM ET (AVOID)
                "NY_PM": (time(13, 30), time(15, 0))       # 1:30-3 PM ET
            }
        else:  # UTC default
            self.tz = pytz.UTC
            self.sessions = {
                "ASIA": (time(0, 0), time(8, 0)),          # 0-8 UTC
                "LONDON": (time(7, 0), time(12, 0)),       # 7-12 UTC
                "NY": (time(13, 0), time(21, 0))           # 13-21 UTC (includes DST variance)
            }
            self.killzones = {
                "LONDON_OPEN": (time(7, 0), time(10, 0)),  # 7-10 UTC
                "NY_AM": (time(14, 30), time(16, 0)),      # 14:30-16:00 UTC (9:30-11 AM ET)
                "NY_PM": (time(18, 30), time(20, 0))       # 18:30-20:00 UTC (1:30-3 PM ET)
            }

    def _time_in_range(self, t, start, end):
        """Check if time t is in range, handling midnight crossing."""
        if start <= end:
            return start <= t <= end
        else:
            # Crosses midnight
            return t >= start or t <= end

    def evaluate(self, ts):
        """
        Evaluate time conditions for trading permission.
        
        Args:
            ts: Timestamp (datetime with timezone)
        
        Returns:
            dict with session, killzone, permission, and raw time info
        """
        ts = ts.astimezone(self.tz)
        now = ts.time()

        session = None
        for s, (start, end) in self.sessions.items():
            if self._time_in_range(now, start, end):
                session = s
                break

        killzone = None
        for kz, (start, end) in self.killzones.items():
            if self._time_in_range(now, start, end):
                killzone = kz
                break

        return {
            "session": session,
            "killzone": killzone,
            "permission": killzone is not None and killzone != "NY_LUNCH",
            "time_str": now.strftime("%H:%M"),
            "timezone": self.timezone_mode
        }
