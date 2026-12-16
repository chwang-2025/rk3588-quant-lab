import json
import itertools
import traceback
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import joblib

from sklearn.ensemble import RandomForestClassifier

import argparse
parser = argparse.ArgumentParser(description="Portable QuantLab experiment")
parser.add_argument("--data", type=Path, help="Directory containing open.csv and close.csv")
parser.add_argument("--out", type=Path, default=Path("outputs/regime"))
parser.add_argument("--models", nargs="+", choices=["randomforest", "lightgbm", "xgboost"], default=["randomforest"])
parser.add_argument("--smoke", action="store_true", help="Three years of synthetic data and only D5 model fits")
args = parser.parse_args()
if "lightgbm" in args.models:
    from lightgbm import LGBMClassifier
if "xgboost" in args.models:
    from xgboost import XGBClassifier
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
OUT = args.out / STAMP
MODELS = OUT / "models"
OUT.mkdir(parents=True)
MODELS.mkdir()
COST = 0.0015
INITIAL = 10000
SEED = 42
results = []

def log(message):
    print(datetime.now().isoformat(), message, flush=True)

if args.data:
    def read(name):
        d = pd.read_csv(args.data / name, index_col=0)
        d.index = pd.to_datetime(d.index, utc=True)
        return d.astype(float)
    close, open_price = read("close.csv"), read("open.csv")
else:
    # Deterministic synthetic data: not downloaded prices or evidence of profit.
    rng = np.random.default_rng(SEED)
    dates = pd.date_range("2022-01-01", "2024-12-31" if args.smoke else "2026-12-12", tz="UTC")
    n_days = len(dates)
    market_ret = np.sin(np.arange(n_days)/28)*.008 + rng.normal(0,.015,n_days)
    prices = 100*np.exp(np.cumsum(market_ret[:,None]+rng.normal(0,.012,(n_days,4)), axis=0))
    close = pd.DataFrame(prices,index=dates,columns=["SYNTH_A","SYNTH_B","SYNTH_C","SYNTH_D"])
    open_price = close.shift(1).fillna(100.)
if not close.index.equals(open_price.index) or not close.columns.equals(open_price.columns):
    raise ValueError("Open and close data must align exactly")
if len(close)<300 or len(close.columns)<2 or close.index.has_duplicates or close.columns.has_duplicates or not close.index.is_monotonic_increasing:
    raise ValueError("Insufficient, unsorted or duplicated data")
if not (close.index.to_series().diff().dropna()==pd.Timedelta(days=1)).all():
    raise ValueError("Daily data must be continuous")
for df in [close, open_price]:
    if not np.isfinite(df.to_numpy()).all() or (df<=0).any().any():
        raise ValueError("Missing or nonpositive prices")

n = len(close.columns)

close.to_csv(OUT / "close.csv")
open_price.to_csv(OUT / "open.csv")

log(f"Symbols: {list(close.columns)}")
log(f"Data range: {close.index.min()} - {close.index.max()}")

def evaluate(name, weights, params=None):
    weights = (
        weights.reindex(close.index)
        .fillna(0)
        .clip(lower=0)
    )

    weights = weights.div(
        weights.sum(axis=1).clip(lower=1),
        axis=0
    )

    # Signal at daily close, execution at next open.
    held = weights.shift(1).fillna(0)

    # Return from current open to following open.
    asset_return = (
        open_price.shift(-1) / open_price - 1
    )

    previous = held.shift(1).fillna(0)
    previous_return = asset_return.shift(1).fillna(0)

    drifted = previous.mul(1 + previous_return)
    denominator = 1 + (
        previous * previous_return
    ).sum(axis=1)

    drifted = drifted.div(
        denominator.replace(0, np.nan),
        axis=0
    ).fillna(0)

    turnover = (
        held - drifted
    ).abs().sum(axis=1)

    gross = (
        held * asset_return
    ).sum(axis=1)

    ret = (
        (1 - COST * turnover) *
        (1 + gross) - 1
    ).iloc[:-1]

    row = {
        "strategy": name,
        "parameters": json.dumps(params or {})
    }

    periods = {
        "research": ("2024-01-01", "2025-01-01"),
        "validation": ("2025-01-01", "2026-01-01"),
        "test": ("2026-01-01", "2027-01-01"),
        "full": ("2024-01-01", "2027-01-01")
    }

    for label, (start, end) in periods.items():
        r = ret.loc[
            (ret.index >= start) &
            (ret.index < end)
        ]

        if len(r) < 30:
            continue

        equity = (1 + r).cumprod()
        peak = equity.cummax().clip(lower=1)

        row[f"{label}_return"] = (
            equity.iloc[-1] - 1
        ) * 100

        row[f"{label}_drawdown"] = (
            equity / peak - 1
        ).min() * 100

        row[f"{label}_sharpe"] = (
            np.sqrt(365) * r.mean() / r.std()
            if r.std() > 0 else 0
        )

        row[f"{label}_exposure"] = (
            held.loc[r.index].sum(axis=1).mean() * 100
        )

        row[f"{label}_days"] = len(r)

    results.append(row)

    pd.DataFrame(results).to_csv(
        OUT / "all_results.csv",
        index=False
    )

    pd.DataFrame({
        "return": ret,
        "equity": INITIAL * (1 + ret).cumprod()
    }).to_csv(OUT / f"{name}.csv")

    log(
        f"{name}: "
        f"research={row.get('research_return', float('nan')):.2f}% "
        f"validation={row.get('validation_return', float('nan')):.2f}% "
        f"test={row.get('test_return', float('nan')):.2f}%"
    )

# 1. Equal-weight benchmark
evaluate(
    "equal_weight",
    pd.DataFrame(
        1 / n,
        index=close.index,
        columns=close.columns
    )
)

# 2. Moving-average trend
for p in [20, 30, 50, 75, 100, 150, 200]:
    signal = close > close.rolling(p).mean()
    evaluate(
        f"sma_{p}",
        signal.astype(float) / n,
        {"period": p}
    )

# 3. Dual moving-average trend
for fast, slow in [
    (10, 50), (20, 50), (20, 100),
    (50, 100), (50, 200)
]:
    signal = (
        close.rolling(fast).mean() >
        close.rolling(slow).mean()
    )

    evaluate(
        f"dual_sma_{fast}_{slow}",
        signal.astype(float) / n
    )

# 4. Cross-sectional momentum
for p, top in itertools.product(
    [20, 30, 60, 90],
    [1, 2, 3]
):
    if top > n:
        continue

    mom = close.pct_change(p)
    rank = mom.rank(
        axis=1,
        ascending=False,
        method="first"
    )

    signal = (rank <= top) & (mom > 0)

    evaluate(
        f"momentum_{p}_top{top}",
        signal.astype(float) / top
    )

# 5. Momentum + trend filter
for p, trend in itertools.product(
    [20, 60, 90],
    [50, 100, 200]
):
    mom = close.pct_change(p)
    top = min(2, n)

    rank = mom.rank(
        axis=1,
        ascending=False,
        method="first"
    )

    signal = (
        (rank <= top) &
        (mom > 0) &
        (close > close.rolling(trend).mean())
    )

    evaluate(
        f"momentum_{p}_trend_{trend}",
        signal.astype(float) / top
    )

# 6. Donchian breakout
for entry, exit_period in [
    (20, 10), (40, 20),
    (55, 20), (90, 30)
]:
    upper = close.rolling(entry).max().shift(1)
    lower = close.rolling(exit_period).min().shift(1)

    signal = pd.DataFrame(
        np.nan,
        index=close.index,
        columns=close.columns
    )

    signal[close > upper] = 1
    signal[close < lower] = 0

    signal = signal.ffill().fillna(0)

    evaluate(
        f"donchian_{entry}_{exit_period}",
        signal / n
    )

# 7. Mean reversion
for p, threshold in itertools.product(
    [10, 20, 30],
    [1.0, 1.5, 2.0]
):
    z = (
        close - close.rolling(p).mean()
    ) / close.rolling(p).std()

    signal = pd.DataFrame(
        np.nan,
        index=close.index,
        columns=close.columns
    )

    signal[z < -threshold] = 1
    signal[z >= 0] = 0

    evaluate(
        f"mean_reversion_{p}_{threshold}",
        signal.ffill().fillna(0) / n
    )

# 8. Volatility targeting
vol = (
    close.pct_change()
    .rolling(30).std() * np.sqrt(365)
)

trend = (
    close > close.rolling(50).mean()
).astype(float)

for target in [0.15, 0.25, 0.40]:
    scale = (
        target / vol
    ).clip(0, 1).fillna(0)

    evaluate(
        f"volatility_{target}",
        trend * scale / n
    )

# 9. Multitimeframe experiment omitted: portable inputs are daily only.
# Original archival leaderboard includes this experiment.
#
# 10. Machine-learning regime recognition
market = (
    1 + close.pct_change().mean(axis=1).fillna(0)
).cumprod()

features = pd.DataFrame(index=market.index)

for p in [5, 10, 20, 30, 60]:
    features[f"momentum_{p}"] = market.pct_change(p)

    features[f"volatility_{p}"] = (
        market.pct_change().rolling(p).std()
    )

    features[f"trend_{p}"] = (
        market / market.rolling(p).mean() - 1
    )

features["breadth"] = trend.mean(axis=1)
features["dispersion"] = close.pct_change().std(axis=1)

HORIZON = 10

future = market.shift(-HORIZON) / market - 1

target = pd.Series(
    np.where(
        future > 0.02, 2,
        np.where(future < -0.02, 0, 1)
    ),
    index=market.index,
    dtype=float
)

target[future.isna()] = np.nan

dataset = features.copy()
dataset["target"] = target

dataset.to_csv(OUT / "features_and_labels.csv")

columns = list(features.columns)

factories = {}

# Search several model parameter combinations.
for depth in [3, 5]:

    factories[f"randomforest_d{depth}"] = (
        lambda depth=depth:
        RandomForestClassifier(
            n_estimators=150,
            max_depth=depth,
            min_samples_leaf=15,
            random_state=SEED,
            n_jobs=2
        )
    )

    factories[f"lightgbm_d{depth}"] = (
        lambda depth=depth:
        LGBMClassifier(
            n_estimators=100,
            learning_rate=0.03,
            max_depth=depth,
            num_leaves=min(12, 2 ** depth),
            random_state=SEED,
            n_jobs=2,
            verbosity=-1
        )
    )

    factories[f"xgboost_d{depth}"] = (
        lambda depth=depth:
        XGBClassifier(
            n_estimators=100,
            learning_rate=0.03,
            max_depth=depth,
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            random_state=SEED,
            n_jobs=2
        )
    )

clean = dataset.replace(
    [np.inf, -np.inf], np.nan
).dropna()

features = features.replace(
    [np.inf, -np.inf], np.nan
)

months = features.index.tz_localize(None).to_period("M").unique()

for name, factory in factories.items():
    if name.rsplit("_d",1)[0] not in args.models or (args.smoke and not name.endswith("d5")):
        continue

    try:
        log(f"Training {name}")

        predictions = pd.Series(
            np.nan,
            index=features.index
        )

        bull_probability = predictions.copy()

        for month in months:

            start = pd.Timestamp(
                month.start_time,
                tz="UTC"
            )

            end = start + pd.offsets.MonthBegin(1)

            cutoff = start - pd.Timedelta(
                days=HORIZON
            )

            train = clean.loc[
                clean.index < cutoff
            ]

            test = features.loc[
                (features.index >= start) &
                (features.index < end)
            ].dropna()

            if len(train) < 180 or test.empty:
                continue

            if train["target"].nunique() < 3:
                continue

            model = factory()

            model.fit(
                train[columns],
                train["target"].astype(int)
            )

            predictions.loc[test.index] = (
                model.predict(test)
            )

            probs = model.predict_proba(test)
            classes = list(model.classes_)

            bull_probability.loc[test.index] = (
                probs[:, classes.index(2)]
            )

            joblib.dump({
                "model": model,
                "features": columns,
                "train_cutoff": str(cutoff),
                "horizon_days": HORIZON,
                "symbols": list(close.columns)
            }, MODELS / f"{name}_{month}.joblib")

        pd.DataFrame({
            "regime": predictions,
            "bull_probability": bull_probability
        }).to_csv(
            OUT / f"{name}_predictions.csv"
        )

        allocation = predictions.map({
            0: 0.0,
            1: 0.5,
            2: 1.0
        }).fillna(0)

        evaluate(
            f"ai_regime_{name}",
            trend.mul(allocation, axis=0) / n
        )

        momentum = close.pct_change(60)
        top = min(2, n)

        rank = momentum.rank(
            axis=1,
            ascending=False,
            method="first"
        )

        selected = (
            (rank <= top) &
            (momentum > 0) &
            (trend > 0)
        ).astype(float)

        evaluate(
            f"adaptive_{name}",
            selected.mul(allocation, axis=0) / top
        )

    except Exception:
        log(f"FAILED: {name}")

        (OUT / f"{name}_error.log").write_text(
            traceback.format_exc()
        )
        raise

# 11. Leaderboard
table = pd.DataFrame(results)

required = [
    "research_return",
    "validation_return",
    "research_sharpe",
    "validation_sharpe"
]

if all(c in table.columns for c in required):

    table["cross_period_positive"] = (
        (table["research_return"] > 0) &
        (table["validation_return"] > 0)
    )

    # Final test returns are not used for ranking.
    table["score"] = (
        table["research_sharpe"].fillna(-10) * 0.3 +
        table["validation_sharpe"].fillna(-10) * 0.7
    )

    table = table.sort_values(
        ["cross_period_positive", "score"],
        ascending=False
    )

table.to_csv(
    OUT / "leaderboard.csv",
    index=False
)

(OUT / "metadata.json").write_text(
    json.dumps({
        "created": STAMP,
        "symbols": list(close.columns),
        "cost_per_side": COST,
        "initial_balance": INITIAL,
        "data_start": str(close.index.min()),
        "data_end": str(close.index.max()),
        "experiments": len(results),
        "random_seed": SEED,
        "paper_research_only": True,
        "data_kind": "user_csv" if args.data else "synthetic",
        "models_requested": args.models
    }, indent=2)
)

log("RESEARCH COMPLETED")

show = [
    "strategy",
    "research_return",
    "validation_return",
    "test_return",
    "full_return",
    "full_drawdown",
    "score"
]

print(
    table[
        [c for c in show if c in table.columns]
    ].head(20).to_string(index=False),
    flush=True
)

