import unittest
import pandas as pd
from backtest import demo_data, validate, run, signals

class TestEngine(unittest.TestCase):
    def test_fee_and_next_open(self):
        df=demo_data(3); df[['open','high','low','close']]=100.
        s,e=run(validate(df),pd.Series([True,True,True]),20.,.01)
        self.assertEqual(e.iloc[0],20.)
        self.assertAlmostEqual(e.iloc[-1],20*.99/1.01)
        self.assertEqual(s['closed_round_trips'],1)
    def test_cash(self):
        df=validate(demo_data(80)); s,e=run(df,pd.Series(False,index=df.index))
        self.assertEqual(s['return_pct'],0.)
        self.assertEqual(s['max_drawdown_pct'],0.)
    def test_gap_and_sma_warmup(self):
        df=demo_data(90); self.assertFalse(signals(df)['sma50'].iloc[:49].any())
        with self.assertRaises(ValueError): validate(df.drop(index=10))
    def test_signal_no_same_bar(self):
        df=demo_data(3); df[['open','high','low','close']]=100.;df.loc[0,['high','close']]=200.
        _,eq=run(validate(df),pd.Series([True,False,False]),20.,0.)
        self.assertEqual(eq.iloc[0],20.)
        self.assertEqual(eq.iloc[-1],20.)

if __name__=='__main__': unittest.main()
