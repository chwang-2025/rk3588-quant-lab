import pandas as pd
from freqtrade.strategy import IStrategy

class ArenaDaily(IStrategy):
    timeframe = "1d"
    can_short = False
    startup_candle_count = 60
    stoploss = -0.05
    minimal_roi = {}
    process_only_new_candles = True
    use_exit_signal = True

    def populate_indicators(self, df, metadata):
        df["upper"] = df["close"].rolling(50).mean()
        df["lower"] = df["upper"]
        if self.timeframe == "4h":
            df["upper"] = df["high"].rolling(20).max().shift(1)
            df["lower"] = df["low"].rolling(10).min().shift(1)

        return df

    def populate_entry_trend(self, df, metadata):
        df["enter_long"] = 0
        df.loc[
            (df["close"] > df["upper"]) &
            (df["volume"] > 0),
            "enter_long"
        ] = 1
        return df

    def populate_exit_trend(self, df, metadata):
        df["exit_long"] = 0
        df.loc[
            (df["close"] < df["lower"]),
            "exit_long"
        ] = 1
        return df

class ArenaBreakout(ArenaDaily):
    timeframe = "4h"
