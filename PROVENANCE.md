# Provenance & scope

Adapted from the user's own 2026-12-16 RK3588 research archive:
- `local/momentum_compare.py`, `local/robustness_yearly.py`: indicators, independent trend comparison, cost and annual analysis. Portable engine refactored to execute previous close signals at the next open and include an explicit final liquidation.
- `board/quantlab/research.py`: market features, ten-day label, expanding monthly model fits with a label-horizon gap, and multi-asset strategy comparisons. Adapted to portable CSV inputs, synthetic demos, and explicit missing-4h handling. Original historical leaderboard retained as research evidence only.
- `board/paperarena/ArenaStrategies.py`, `local/backtest_2026/strategies/Sma50Trend.py`, `board/quantdash/collect.py`, `board/quant_research/ranking.py`, `board/docker-compose.yml`: paper strategy classes, read-only SQLite monitoring and ARM64 container setup. The public version deliberately excludes the historical prediction-file-to-live-trading bridge, network-authenticated dashboard, device-specific configuration and automatic service installation until independently verified.

No third-party strategy implementation or archived API credentials, databases, downloaded price history, or model binaries are included. Freqtrade, pandas, NumPy, scikit-learn, LightGBM and XGBoost are separately installed dependencies governed by their respective licenses. The MIT license is proposed for original/adapted project code; only publish after confirming you own the relevant rights.
