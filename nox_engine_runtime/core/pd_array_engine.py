class PDArrayEngine:
    """
    PD Array Detection Engine
    Detects FVG, Order Blocks, Breakers
    This module detects, it does NOT trade.
    """
    
    def __init__(self):
        self.fvgs = []
        self.order_blocks = []
        self.candle_history = []

    def detect_fvg(self, candles):
        """Detect Fair Value Gap (3-candle imbalance)"""
        if len(candles) < 3:
            return None

        c1, c2, c3 = candles[-3], candles[-2], candles[-1]

        # Bullish FVG (BISI - Buy Side Imbalance Sell Side Inefficiency)
        if c1["high"] < c3["low"]:
            return {
                "type": "BISI",
                "low": c1["high"],
                "high": c3["low"],
                "ce": (c1["high"] + c3["low"]) / 2,
                "direction": "bullish",
                "timestamp": c3["timestamp"]
            }

        # Bearish FVG (SIBI - Sell Side Imbalance Buy Side Inefficiency)
        if c1["low"] > c3["high"]:
            return {
                "type": "SIBI",
                "low": c3["high"],
                "high": c1["low"],
                "ce": (c3["high"] + c1["low"]) / 2,
                "direction": "bearish",
                "timestamp": c3["timestamp"]
            }

        return None

    def detect_order_block(self, candles):
        """Detect Order Block (last opposing candle before displacement)"""
        if len(candles) < 4:
            return None

        c1, c2, c3, c4 = candles[-4], candles[-3], candles[-2], candles[-1]

        # Bullish OB: bearish candle followed by bullish displacement
        if c2["close"] < c2["open"]:  # c2 is bearish
            if c3["close"] > c3["open"] and c4["close"] > c4["open"]:  # displacement up
                if c4["close"] > c2["high"]:  # broke structure
                    return {
                        "type": "BULLISH_OB",
                        "high": c2["high"],
                        "low": c2["low"],
                        "direction": "bullish",
                        "timestamp": c2["timestamp"]
                    }

        # Bearish OB: bullish candle followed by bearish displacement
        if c2["close"] > c2["open"]:  # c2 is bullish
            if c3["close"] < c3["open"] and c4["close"] < c4["open"]:  # displacement down
                if c4["close"] < c2["low"]:  # broke structure
                    return {
                        "type": "BEARISH_OB",
                        "high": c2["high"],
                        "low": c2["low"],
                        "direction": "bearish",
                        "timestamp": c2["timestamp"]
                    }

        return None

    def update(self, candle):
        """Update with new candle and detect PD arrays"""
        self.candle_history.append(candle)
        
        # Keep only last 20 candles for efficiency
        if len(self.candle_history) > 20:
            self.candle_history = self.candle_history[-20:]

        # Detect FVG
        fvg = self.detect_fvg(self.candle_history)
        if fvg:
            self.fvgs.append(fvg)

        # Detect Order Block
        ob = self.detect_order_block(self.candle_history)
        if ob:
            self.order_blocks.append(ob)

    def check_price_in_pd_array(self, price):
        """Check if price is inside any active PD array"""
        for pd_array in self.active_pd_arrays():
            if pd_array["low"] <= price <= pd_array["high"]:
                ce = pd_array.get("ce", (pd_array["high"] + pd_array["low"]) / 2)
                return {
                    "in_pd_array": True,
                    "type": pd_array.get("type"),
                    "direction": pd_array["direction"],
                    "at_ce": abs(price - ce) / (pd_array["high"] - pd_array["low"]) < 0.1 if pd_array["high"] != pd_array["low"] else False
                }
        return {"in_pd_array": False}

    def active_pd_arrays(self):
        """Return only most recent relevant PD arrays"""
        return self.fvgs[-5:] + self.order_blocks[-3:]

    def evaluate(self, candle):
        """Main evaluation - returns current PD array state"""
        self.update(candle)
        
        price_check = self.check_price_in_pd_array(candle["close"])
        
        return {
            "fvg_count": len(self.fvgs),
            "ob_count": len(self.order_blocks),
            "latest_fvg": self.fvgs[-1] if self.fvgs else None,
            "latest_ob": self.order_blocks[-1] if self.order_blocks else None,
            "price_in_pd_array": price_check["in_pd_array"],
            "pd_array_type": price_check.get("type"),
            "pd_array_direction": price_check.get("direction"),
            "at_ce": price_check.get("at_ce", False)
        }
