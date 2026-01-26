import ccxt
import time


def live_feed(symbol="BTC/USDT", timeframe="1m"):
    """
    Live candle feed from exchange (Binance via CCXT)
    Yields new candles as they form
    """
    exchange = ccxt.binance()
    last_timestamp = None

    while True:
        ohlc = exchange.fetch_ohlcv(symbol, timeframe, limit=2)
        candle = ohlc[-1]

        timestamp = candle[0]

        if timestamp != last_timestamp:
            last_timestamp = timestamp
            yield {
                "timestamp": timestamp,
                "open": candle[1],
                "high": candle[2],
                "low": candle[3],
                "close": candle[4],
                "volume": candle[5]
            }

        time.sleep(1)
