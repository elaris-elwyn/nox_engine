import time
import pandas as pd


class ReplayEngine:
    def __init__(self, dataframe, candle_processor):
        self.df = dataframe
        self.processor = candle_processor

    def run(self, speed: float = 0.0):
        """
        Replay candles sequentially.
        speed = seconds between candles (0 = instant)
        """

        for index, candle in self.df.iterrows():
            # Extract timestamp properly - handle both Series and scalar
            ts = candle["timestamp"]
            if isinstance(ts, pd.Series):
                ts = ts.iloc[0]
            if isinstance(ts, pd.Timestamp):
                ts = ts.to_pydatetime()
            
            candle_data = {
                "timestamp": ts,
                "open": float(candle["open"].iloc[0] if isinstance(candle["open"], pd.Series) else candle["open"]),
                "high": float(candle["high"].iloc[0] if isinstance(candle["high"], pd.Series) else candle["high"]),
                "low": float(candle["low"].iloc[0] if isinstance(candle["low"], pd.Series) else candle["low"]),
                "close": float(candle["close"].iloc[0] if isinstance(candle["close"], pd.Series) else candle["close"]),
                "volume": float(candle["volume"].iloc[0] if isinstance(candle["volume"], pd.Series) else candle.get("volume", 0))
            }

            # 🔥 ONE candle at a time (NO future access)
            self.processor.on_new_candle(candle_data)

            if speed > 0:
                time.sleep(speed)
