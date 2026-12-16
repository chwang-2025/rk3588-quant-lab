"""Read-only Freqtrade-style SQLite monitor. No order placement or credentials."""
import argparse
import json
from pathlib import Path
import sqlite3
from datetime import datetime,timezone


def read_db(path, initial=20.):
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=5) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('BEGIN')
        n,opened,profit=db.execute("SELECT COUNT(*), COALESCE(SUM(CASE WHEN is_open=1 THEN 1 ELSE 0 END),0), COALESCE(SUM(CASE WHEN is_open=0 THEN close_profit_abs ELSE 0 END),0) FROM trades").fetchone()
        records=db.execute('SELECT close_date,close_profit_abs FROM trades WHERE is_open=0 ORDER BY close_date,id').fetchall()
        # Realized equity is NOT mark-to-market wallet equity.
        equity=initial; peak=initial; dd=0.
        for _,pnl in records:
            equity+=float(pnl or 0);peak=max(peak,equity);dd=max(dd,1-equity/peak)
        result=dict(closed=n-opened,opened=opened,realized_profit=float(profit),realized_equity=equity,realized_drawdown_pct=100*dd,wallet_equity=None,wallet_drawdown_pct=None)
        # For versions with wallet_history, aggregate only valid bot-managed USDT snapshots.
        try:
            h=db.execute("SELECT timestamp,SUM(total_quote) FROM wallet_history WHERE bot_managed=1 AND quote_currency='USDT' GROUP BY timestamp HAVING COUNT(total_quote)=COUNT(*) ORDER BY timestamp").fetchall()
        except sqlite3.OperationalError:
            h=[]
        if h:
            peak=initial;dd=0.
            for _,v in h:
                peak=max(peak,v);dd=max(dd,1-v/peak)
            result.update(wallet_equity=float(h[-1][1]),wallet_drawdown_pct=100*dd,wallet_timestamp=str(h[-1][0]))
        return result


def make_demo(path):
    path.mkdir(parents=True,exist_ok=True)
    for name,pnls in [('daily-base',[.12,-.20,.45]),('breakout-base',[-.15,.10])]:
        p=path/(name+'.sqlite')
        if p.exists(): continue
        with sqlite3.connect(p) as db:
            db.execute('CREATE TABLE trades(id INTEGER PRIMARY KEY,is_open INTEGER,close_date TEXT,close_profit_abs REAL)')
            db.executemany('INSERT INTO trades VALUES (?,?,?,?)',[(i+1,0,f'2026-01-{i+1:02}',v) for i,v in enumerate(pnls)])


def main():
    p=argparse.ArgumentParser();p.add_argument('--db-dir',type=Path,default=Path('runtime/demo'));p.add_argument('--demo',action='store_true');p.add_argument('--initial',type=float,default=20.);p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.initial<=0: p.error('initial capital must be positive')
    if a.demo: make_demo(a.db_dir)
    rows=[]
    for f in sorted(a.db_dir.glob('*.sqlite')):
        try: rows.append({'account':f.stem,**read_db(f,a.initial)})
        except (sqlite3.Error,OSError) as e: rows.append({'account':f.stem,'error':str(e)})
    report={'as_of':datetime.now(timezone.utc).isoformat(),'source':'synthetic demo' if a.demo else 'read-only database','accounts':rows}
    data=json.dumps(report,indent=2); print(data)
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True);tmp=a.out.with_suffix('.tmp');tmp.write_text(data);tmp.replace(a.out)

if __name__=='__main__': main()
