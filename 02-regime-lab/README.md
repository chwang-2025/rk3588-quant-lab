# 02 — Market Regime Lab / AI 市场状态研究

从原 `board/quantlab/research.py` 移植的多资产研究实验室，支持传统均线、动量、突破、均值回归、波动率缩放，以及 Random Forest、LightGBM、XGBoost 市场状态识别。

```sh
cd 02-regime-lab
python -m pip install -r requirements.txt
python research.py --smoke
python research.py --models randomforest
# Optional additional model families
python -m pip install -r requirements-optional.txt
python research.py --models randomforest lightgbm xgboost
# User-supplied aligned daily CSV matrices
python research.py --data /path/to/data --models randomforest
```

输入目录须有 `open.csv`、`close.csv`，第一列 UTC 日期，其余每列为同一标的的开盘/收盘价。两个矩阵严格按日期与列名对齐。默认数据为合成样本。`--smoke` 只训练选中模型的 D5 版本，并减少合成时间跨度；完整模式训练 D3/D5。输出目录包含模型、预测、权益、指标和 leaderboard。

原实现使用未来 10 日市场收益构造三分类标签（低于 -2%、中间、高于 +2%），按月扩大训练窗口，训练末端与预测月之间预留标签时长。交易信号移动一日后才影响开盘到开盘收益；费用按组合权重变动近似计入。排序使用 2024/2025 的历史夏普值，2026 结果单独展示；实际研究中已查看过 2026，不能再当作严格未见样本。原组合连续权重假设不适用于 20 USDT 的真实最小订单约束。本公开版不含原多周期 4h 数据依赖，不是 63 个历史实验的逐位复现。

`historical/` 是原始 2026-12-13 的 63 个历史策略结果与元数据，仅保留聚合研究统计，不含行情或训练权重。2026 年是截至 12 月的数据。所有模型都只是研究用途；训练产物不直接进入在线交易系统。

English: portable version of the archived QuantLab, with daily inputs, purged expanding-window monthly classification, delayed execution and portfolio turnover costs. Optional LightGBM and XGBoost. Historical results are separate from synthetic demos and cannot establish live profitability.
