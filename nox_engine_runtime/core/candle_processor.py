class CandleProcessor:
    def __init__(self, engine):
        self.engine = engine

    def on_new_candle(self, candle):
        self.engine.process(candle)

