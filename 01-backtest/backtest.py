"""Portable single-asset spot trend backtest (no exchange connectivity)."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd


def demo_data(n=400):
    rng = np.random.default_rng(42)
    close = 100 * np.exp(np.cumsum(np.sin(np.arange(n)/22)*.007 + rng.normal(0,.012,n)))
    op = np.r_[100., close[:-1]]
    return pd.DataFrame(dict(date=pd.date_range('2025-01-01', periods=n, tz='UTC'),
        open=op, high=np.maximum(op,close)*1.01, low=np.minimum(op,close)*.99, close=close))


def validate(df):
    df = df[['date','open','high','low','close']].copy()
    df['date'] = pd.to_datetime(df.date, utc=True)
    if df.date.isna().any() or not df.date.is_monotonic_increasing or df.date.duplicated().any():
        raise ValueError('Dates must be unique, valid and sorted')
    if len(df)<2 or not (df.date.diff().dropna()==pd.Timedelta(days=1)).all():
        raise ValueError('Expected continuous daily UTC bars')
    for col in ('open','high','low','close'):
        df[col] = pd.to_numeric(df[col], errors='raise')
    if not np.isfinite(df[['open','high','low','close']]).all().all() or (df[['open','high','low','close']]<=0).any().any():
        raise ValueError('Invalid price')
    if (df.high<df[['open','close','low']].max(axis=1)).any() or (df.low>df[['open','close']].min(axis=1)).any():
        raise ValueError('Invalid OHLC bounds')
    return df


def signals(df):
    c = df.close
    result = {'hold':pd.Series(True,index=df.index)}
    for p in (20,50,100,200): result[f'sma{p}'] = c>c.rolling(p).mean()
    for a,b in ((10,30),(20,60)):
        result[f'ema{a}_{b}'] = (c.ewm(span=a,adjust=False).mean()>c.ewm(span=b,adjust=False).mean()) & (c.rolling(b).count()==b)
    for a,b in ((20,10),(55,20)):
        upper,lower = df.high.rolling(a).max().shift(1),df.low.rolling(b).min().shift(1)
        state=False; v=[]
        for price,u,l in zip(c,upper,lower):
            if state and price<l: state=False
            elif not state and price>u: state=True
            v.append(state)
        result[f'donchian{a}_{b}']=pd.Series(v,index=df.index)
    return result


def run(df, signal, initial=20., fee=.0015):
    if not initial>0 or not 0<=fee<1: raise ValueError('Invalid capital or fee')
    if len(signal)!=len(df): raise ValueError('Signal length mismatch')
    cash,qty,trades=initial,0.,0
    equity=[]
    for i,(op,close) in enumerate(zip(df.open,df.close)):
        # A close at i-1 cannot transact until open i.
        want=bool(signal.iloc[i-1]) if i else False
        if want and qty==0:
            qty=cash/(op*(1+fee)); cash=0.
        elif not want and qty>0:
            cash=qty*op*(1-fee); qty=0.; trades+=1
        if i==len(df)-1 and qty>0:
            cash=qty*close*(1-fee); qty=0.; trades+=1
        equity.append(cash+qty*close)
    eq=pd.Series(equity,index=df.date)
    peak=eq.cummax().clip(lower=initial)
    daily=eq.pct_change().dropna()
    summary=dict(return_pct=float((eq.iloc[-1]/initial-1)*100),
        max_drawdown_pct=float((1-eq/peak).max()*100), closed_round_trips=trades,
        sharpe_daily_annualized=float(np.sqrt(365)*daily.mean()/daily.std()) if daily.std()>0 else 0.)
    return summary,eq


def main():
    p=argparse.ArgumentParser(); p.add_argument('--csv',type=Path);p.add_argument('--fee',type=float,default=.0015);p.add_argument('--capital',type=float,default=20.);p.add_argument('--out',type=Path,default=Path('outputs/backtest'))
    a=p.parse_args(); df=validate(pd.read_csv(a.csv) if a.csv else demo_data()); a.out.mkdir(parents=True,exist_ok=True)
    rows=[]; curves={}
    for name,signal in signals(df).items():
        stat,curve=run(df,signal,a.capital,a.fee);rows.append({'strategy':name,**stat});curves[name]=curve
    pd.DataFrame(rows).to_csv(a.out/'metrics.csv',index=False);pd.DataFrame(curves).to_csv(a.out/'equity.csv')
    print(json.dumps({'data':'user CSV' if a.csv else 'SYNTHETIC','results':rows},indent=2))

if __name__=='__main__': main()
