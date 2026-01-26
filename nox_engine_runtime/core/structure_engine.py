class StructureEngine:
    def __init__(self):
        self.last_high = None
        self.last_low = None
        self.bias = None

    def evaluate(self, candle):
        result = None

        if self.last_high and candle["close"] > self.last_high:
            result = "BOS_UP"
            self.bias = "bullish"

        if self.last_low and candle["close"] < self.last_low:
            result = "BOS_DOWN"
            self.bias = "bearish"

        self.last_high = candle["high"]
        self.last_low = candle["low"]

        return {
            "event": result,
            "bias": self.bias
        }
