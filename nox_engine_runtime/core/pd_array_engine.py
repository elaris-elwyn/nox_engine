class PDArrayEngine:
    """
    PD Array Detection Engine (Extended)
    Detects:
    - FVG (BISI / SIBI)
    - Order Blocks
    - Breaker Blocks
    - Balanced Price Range (BPR)
    - Rejection Blocks

    Detects only. NEVER trades.
    """

    def __init__(self):
        self.candle_history = []

        self.fvgs = []
        self.order_blocks = []
        self.breaker_blocks = []
        self.bprs = []
        self.rejection_blocks = []

    # =========================
    # FAIR VALUE GAP
    # =========================
    def detect_fvg(self, candles):
        if len(candles) < 3:
            return None

        c1, _, c3 = candles[-3], candles[-2], candles[-1]

        if c1["high"] < c3["low"]:  # Bullish
            return {
                "type": "BISI",
                "low": c1["high"],
                "high": c3["low"],
                "ce": (c1["high"] + c3["low"]) / 2,
                "direction": "bullish",
                "timestamp": c3["timestamp"],
                "fresh": True
            }

        if c1["low"] > c3["high"]:  # Bearish
            return {
                "type": "SIBI",
                "low": c3["high"],
                "high": c1["low"],
                "ce": (c3["high"] + c1["low"]) / 2,
                "direction": "bearish",
                "timestamp": c3["timestamp"],
                "fresh": True
            }

        return None

    # =========================
    # ORDER BLOCK
    # =========================
    def detect_order_block(self, candles):
        if len(candles) < 4:
            return None

        c2, c4 = candles[-3], candles[-1]

        # Bullish OB
        if c2["close"] < c2["open"] and c4["close"] > c2["high"]:
            return {
                "type": "BULLISH_OB",
                "low": c2["low"],
                "high": c2["high"],
                "direction": "bullish",
                "timestamp": c2["timestamp"],
                "valid": True
            }

        # Bearish OB
        if c2["close"] > c2["open"] and c4["close"] < c2["low"]:
            return {
                "type": "BEARISH_OB",
                "low": c2["low"],
                "high": c2["high"],
                "direction": "bearish",
                "timestamp": c2["timestamp"],
                "valid": True
            }

        return None

    # =========================
    # BREAKER BLOCK
    # =========================
    def detect_breaker_block(self, candle):
        for ob in self.order_blocks:
            if not ob.get("valid", False):
                continue

            if ob["direction"] == "bullish" and candle["close"] < ob["low"]:
                ob["valid"] = False
                return {
                    "type": "BEARISH_BREAKER",
                    "low": ob["low"],
                    "high": ob["high"],
                    "direction": "bearish",
                    "timestamp": candle["timestamp"]
                }

            if ob["direction"] == "bearish" and candle["close"] > ob["high"]:
                ob["valid"] = False
                return {
                    "type": "BULLISH_BREAKER",
                    "low": ob["low"],
                    "high": ob["high"],
                    "direction": "bullish",
                    "timestamp": candle["timestamp"]
                }

        return None

    # =========================
    # BALANCED PRICE RANGE
    # =========================
    def detect_bpr(self):
        if len(self.fvgs) < 2:
            return None

        fvg1, fvg2 = self.fvgs[-2], self.fvgs[-1]

        if fvg1["direction"] != fvg2["direction"]:
            overlap_low = max(fvg1["low"], fvg2["low"])
            overlap_high = min(fvg1["high"], fvg2["high"])

            if overlap_low < overlap_high:
                return {
                    "type": "BPR",
                    "low": overlap_low,
                    "high": overlap_high,
                    "direction": "neutral",
                    "timestamp": fvg2["timestamp"]
                }

        return None

    # =========================
    # REJECTION BLOCK
    # =========================
    def detect_rejection_block(self, candle):
        body = abs(candle["close"] - candle["open"])
        wick = (candle["high"] - candle["low"]) - body

        if wick > body * 2:
            return {
                "type": "REJECTION_BLOCK",
                "low": candle["low"],
                "high": candle["high"],
                "direction": "bullish" if candle["close"] > candle["open"] else "bearish",
                "timestamp": candle["timestamp"]
            }

        return None

    # =========================
    # UPDATE LOOP
    # =========================
    def update(self, candle):
        self.candle_history.append(candle)
        self.candle_history = self.candle_history[-25:]

        fvg = self.detect_fvg(self.candle_history)
        if fvg:
            self.fvgs.append(fvg)

        ob = self.detect_order_block(self.candle_history)
        if ob:
            self.order_blocks.append(ob)

        breaker = self.detect_breaker_block(candle)
        if breaker:
            self.breaker_blocks.append(breaker)

        bpr = self.detect_bpr()
        if bpr:
            self.bprs.append(bpr)

        rejection = self.detect_rejection_block(candle)
        if rejection:
            self.rejection_blocks.append(rejection)

    # =========================
    # ACTIVE PD ARRAYS
    # =========================
    def active_pd_arrays(self):
        return (
            self.order_blocks[-2:] +
            self.fvgs[-3:] +
            self.breaker_blocks[-2:] +
            self.bprs[-1:] +
            self.rejection_blocks[-1:]
        )

    # =========================
    # PRICE CHECK
    # =========================
    def check_price(self, price):
        for pd in self.active_pd_arrays():
            if pd["low"] <= price <= pd["high"]:
                ce = (pd["low"] + pd["high"]) / 2
                return {
                    "in_pd_array": True,
                    "type": pd["type"],
                    "direction": pd["direction"],
                    "at_ce": abs(price - ce) / (pd["high"] - pd["low"]) < 0.15
                }
        return {"in_pd_array": False}

    # =========================
    # PUBLIC INTERFACE
    # =========================
    def evaluate(self, candle):
        self.update(candle)

        price_state = self.check_price(candle["close"])

        return {
            "active_pd_arrays": len(self.active_pd_arrays()),
            "latest_fvg": self.fvgs[-1] if self.fvgs else None,
            "latest_ob": self.order_blocks[-1] if self.order_blocks else None,
            "latest_breaker": self.breaker_blocks[-1] if self.breaker_blocks else None,
            "latest_bpr": self.bprs[-1] if self.bprs else None,
            "latest_rejection": self.rejection_blocks[-1] if self.rejection_blocks else None,
            **price_state
        }
