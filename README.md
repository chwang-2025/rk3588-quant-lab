# RK3588 Quant Lab / 嵌入式量化研究实验室

A research-only, ARM64-oriented quantitative trading toolkit. Three cumulative releases turn a paused RK3588 research prototype into reproducible, independently runnable projects.

| Release (China time) | Module | Focus |
|---|---|---|
| 2026-12-17 / v0.1.0 | `01-backtest` | Offline trend backtesting, costs and equity metrics |
| 2026-12-23 / v0.2.0 | `02-regime-lab` | Multi-asset research and walk-forward ML |
| 2026-12-30 / v0.3.0 | `03-edge-paper-arena` | ARM64 paper-trading configuration and read-only monitoring |

Follow the README of each released module. Each has an offline demonstration; no exchange credentials are required. The future modules will appear on the default branch at their release dates (staging branches are public).

本项目源于 RK3588 上的现货量化研究。重点是数据审计、按时间切分验证、资源管理和工程复现，而不是承诺盈利。原研究中的七个模拟账户在 2026-12-16 暂停时均没有成交记录；历史回测不是实盘绩效。源项目中的训练模型、大型历史行情、个人数据库、原始配置和第三方策略未随本仓库发布。

See `RESEARCH_NOTES.md` for historical context and `PROVENANCE.md` for adaptation details. All demos use synthetic fixtures; original results are explicitly labeled. No real-money trading, leverage, or automatic deployment to a physical device is included.
