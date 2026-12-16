# 01 — Trend Backtest / 趋势策略回测工具

基于原项目的 `momentum_compare.py` 与 `robustness_yearly.py`，独立比较持币、SMA、EMA 和 Donchian 突破。重写了成交时点与费用计算；输出净值和风险指标，支持本地 CSV。

```sh
cd 01-backtest
python -m pip install -r requirements.txt
python -m unittest -v
python backtest.py
python backtest.py --csv your_daily.csv --capital 20 --fee 0.0015
```

CSV 列：`date,open,high,low,close`，UTC 连续日线、按时间排序、无未收盘 K 线。默认生成确定性的合成数据，不是实际行情。信号在当前收盘生成，下一根开盘成交；最后一根收盘强制清仓。费用按每边计，净值包含未实现损益。不模拟盘口、滑点、最小订单、止损、多资产仓位或成交失败。结果与 Freqtrade 原始回测口径不同，不应强行对齐收益。

English: a small reproducible offline trend backtest with explicit next-open execution, per-side fees, OHLC checks and equity drawdown. Run the commands above using the synthetic demo or your own legally obtained completed daily candles.
