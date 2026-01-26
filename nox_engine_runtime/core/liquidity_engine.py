class LiquidityEngine:
    def __init__(self):
        self.highs = []
        self.lows = []

    def update(self, candle):
        self.highs.append(candle["high"])
        self.lows.append(candle["low"])

    def evaluate(self):
        if len(self.highs) < 5:
            return {}

        eqh = max(self.highs[-5:])
        eql = min(self.lows[-5:])

        return {
            "EQH": eqh,
            "EQL": eql
        }
