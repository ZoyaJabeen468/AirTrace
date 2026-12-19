"""The forecasting models. All predict observed PM2.5 on D+1 and D+2.

* Persistence (baseline): tomorrow = today. Simple, and hard to beat for PM2.5.
* LightGBM: gradient-boosted decision trees on the tabular features.
* LSTM: a recurrent neural network that reads the last 14 days of features as a sequence.
* Combined: the average of LightGBM and the LSTM, the forecast the website shows.

Fix 7 (walk-forward test, Nov 2025 - Dec 2026, same days for every model; skill = how much
smaller the mean absolute error is than persistence):

    tomorrow / day after     LightGBM      old LSTM      LSTM now     combined
    skill vs persistence     8.7 / 11.3    -6.3 / 5.9    7.1 / 11.0   10.5 / 13.5

The old LSTM learned the level from scratch, trained a fixed 40 epochs and used one
random start. It now learns the change from today's level, stops at the epoch that does
best on the last 60 days, and averages 3 networks. Alone it is still a little behind
LightGBM; the two make different errors, so their average beats both (lower error in
10 and 11 of 14 test months; bootstrap 95% interval of the gain over LightGBM
0.07-0.38 and 0.18-0.56 µg/m³).

Both learned models train on log(1 + PM2.5): pollution is skewed (a few 400+ days), and
the log scale stops those days from dominating training. Predictions are turned back
with exp(x) - 1.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from airtrace.forecast.features import FEATURES, HORIZONS

SEED = 42


# ---------- LightGBM -------------------------------------------------------------------


def _lgb_frame(df: pd.DataFrame, cities: list[str]) -> pd.DataFrame:
    x = df[FEATURES].copy()
    x["city"] = pd.Categorical(df["city_code"], categories=cities)
    return x


class LightGBMForecaster:
    """One LightGBM model per horizon (the "direct" multi-horizon strategy)."""

    name = "lightgbm"
    params = {
        "objective": "l1",  # optimise mean absolute error directly
        "learning_rate": 0.03,
        "num_leaves": 31,
        "min_data_in_leaf": 40,
        "feature_fraction": 0.8,
        "bagging_fraction": 0.8,
        "bagging_freq": 1,
        "lambda_l2": 1.0,
        "seed": SEED,
        "deterministic": True,
        "force_row_wise": True,
        "verbose": -1,
    }

    def __init__(self, rounds: int = 2000, early_stop_days: int = 60):
        self.rounds = rounds
        self.early_stop_days = early_stop_days
        self.boosters: dict[int, object] = {}
        self.cities: list[str] = []

    def fit(self, train: pd.DataFrame) -> LightGBMForecaster:
        import lightgbm as lgb

        self.cities = sorted(train["city_code"].unique())
        for h in HORIZONS:
            rows = train[train[f"y_{h}"].notna()].sort_values("issue_date")
            # the most recent days are the validation set for early stopping (time order!)
            cut = rows["issue_date"].max() - pd.Timedelta(days=self.early_stop_days)
            fit, val = rows[rows["issue_date"] <= cut], rows[rows["issue_date"] > cut]
            dfit = lgb.Dataset(_lgb_frame(fit, self.cities), np.log1p(fit[f"y_{h}"]))
            dval = lgb.Dataset(
                _lgb_frame(val, self.cities), np.log1p(val[f"y_{h}"]), reference=dfit
            )
            self.boosters[h] = lgb.train(
                self.params,
                dfit,
                num_boost_round=self.rounds,
                valid_sets=[dval],
                callbacks=[lgb.early_stopping(100, verbose=False)],
            )
        return self

    def predict(self, rows: pd.DataFrame) -> dict[int, np.ndarray]:
        x = _lgb_frame(rows, self.cities)
        return {
            h: np.expm1(b.predict(x, num_iteration=b.best_iteration))
            for h, b in self.boosters.items()
        }

    def importance(self, h: int = 1) -> pd.Series:
        b = self.boosters[h]
        return pd.Series(b.feature_importance("gain"), index=b.feature_name()).sort_values(
            ascending=False
        )


# ---------- LSTM -----------------------------------------------------------------------


class LSTMForecaster:
    """Reads the last `window` days of features for a city and predicts D+1 and D+2.

    Missing values (days without sensors) are filled with 0 after standardising, and a
    0/1 "is missing" flag per feature tells the network which zeros are real.
    """

    name = "lstm"

    def __init__(
        self,
        window: int = 14,
        hidden: int = 64,
        epochs: int = 60,
        lr: float = 1e-3,
        residual: bool = True,
        val_days: int | None = 60,
        seeds: int = 3,
        dropout: float = 0.2,
        weight_decay: float = 1e-4,
    ):
        self.window, self.hidden, self.epochs, self.lr = window, hidden, epochs, lr
        # Fix 7 options. residual: learn the CHANGE from today's level (log scale) instead
        # of the level itself. val_days: hold out the last days and keep the epoch with the
        # lowest error there (early stopping). seeds: average several networks.
        self.residual, self.val_days, self.seeds = residual, val_days, seeds
        self.dropout, self.weight_decay = dropout, weight_decay

    @staticmethod
    def _anchor(rows: pd.DataFrame) -> np.ndarray:
        """Today's best-known level on the log scale: observed today, else the 7-day mean,
        else CAMS corrected by its recent bias."""
        cams = rows["cams_lag0"] + rows["cams_bias7"].fillna(0)
        level = rows["truth_lag0"].fillna(rows["truth_mean7"]).fillna(cams).fillna(0)
        return np.log1p(level.clip(lower=0).to_numpy(dtype="float64"))

    # -- data ---------------------------------------------------------------------------
    def _matrix(self, df: pd.DataFrame) -> np.ndarray:
        x = df[FEATURES].to_numpy(dtype="float64")
        x[:, :7] = np.log1p(np.clip(x[:, :7], 0, None))  # PM2.5 columns on the log scale
        missing = np.isnan(x)
        z = (x - self.mean_) / self.std_
        z[missing] = 0.0
        return np.concatenate([z, missing.astype("float64")], axis=1).astype("float32")

    def _sequences(self, df: pd.DataFrame, keep: pd.Series):
        """Windows ending on every row where `keep` is true. df is sorted by city, date
        and has a continuous daily index per city (as make_supervised produces)."""
        xs, idx = [], []
        for _, g in df.groupby("city_code", sort=False):
            m = self._matrix(g)
            pad = np.zeros((self.window - 1, m.shape[1]), dtype="float32")
            m = np.concatenate([pad, m])
            for i, (row_id, k) in enumerate(zip(g.index, keep.loc[g.index], strict=True)):
                if k:
                    xs.append(m[i : i + self.window])
                    idx.append(row_id)
        return np.stack(xs) if xs else np.zeros((0, self.window, 1), "float32"), idx

    # -- model --------------------------------------------------------------------------
    def _net(self, n_features: int, n_cities: int):
        import torch
        from torch import nn

        dropout = self.dropout

        class Net(nn.Module):
            def __init__(self, hidden):
                super().__init__()
                self.city = nn.Embedding(n_cities + 1, 4)
                self.lstm = nn.LSTM(n_features + 4, hidden, batch_first=True)
                self.head = nn.Sequential(
                    nn.Dropout(dropout),
                    nn.Linear(hidden, 32),
                    nn.ReLU(),
                    nn.Linear(32, len(HORIZONS)),
                )

            def forward(self, x, city):
                e = self.city(city).unsqueeze(1).expand(-1, x.shape[1], -1)
                out, _ = self.lstm(torch.cat([x, e], dim=2))
                return self.head(out[:, -1])

        return Net(self.hidden)

    def _city_ids(self, cities) -> np.ndarray:
        return np.array([self.city_index_.get(c, len(self.city_index_)) for c in cities])

    def fit(self, train: pd.DataFrame) -> LSTMForecaster:
        import torch

        torch.manual_seed(SEED)
        np.random.seed(SEED)
        train = train.sort_values(["city_code", "issue_date"])
        raw = train[FEATURES].to_numpy(dtype="float64")
        raw[:, :7] = np.log1p(np.clip(raw[:, :7], 0, None))
        self.mean_ = np.nanmean(raw, axis=0)
        self.std_ = np.nanstd(raw, axis=0) + 1e-6
        self.city_index_ = {c: i for i, c in enumerate(sorted(train["city_code"].unique()))}

        y_all = np.log1p(train[[f"y_{h}" for h in HORIZONS]].to_numpy(dtype="float64"))
        has_y = ~np.isnan(y_all).all(axis=1)
        x, idx = self._sequences(train, pd.Series(has_y, index=train.index))
        rows = train.loc[idx]
        y = np.log1p(rows[[f"y_{h}" for h in HORIZONS]].to_numpy(dtype="float64"))
        if self.residual:
            y = y - self._anchor(rows)[:, None]
        mask = ~np.isnan(y)
        y = np.nan_to_num(y)
        city = self._city_ids(rows["city_code"])
        if self.val_days:
            cut = rows["issue_date"].max() - pd.Timedelta(days=self.val_days)
            is_val = (rows["issue_date"] > cut).to_numpy()
        else:
            is_val = np.zeros(len(rows), dtype=bool)

        X, Y, M = torch.tensor(x), torch.tensor(y, dtype=torch.float32), torch.tensor(mask)
        C = torch.tensor(city)
        fit_i = torch.tensor(np.flatnonzero(~is_val))
        val_i = torch.tensor(np.flatnonzero(is_val))

        def mae(pred, j):
            return (torch.abs(pred - Y[j]) * M[j]).sum() / M[j].sum().clamp(min=1)

        self.nets_ = []
        for seed in range(self.seeds):
            torch.manual_seed(SEED + seed)
            net = self._net(x.shape[2], len(self.city_index_))
            opt = torch.optim.Adam(net.parameters(), lr=self.lr, weight_decay=self.weight_decay)
            best, best_state = float("inf"), None
            for _ in range(self.epochs):
                net.train()
                order = fit_i[torch.randperm(len(fit_i))]
                for b in range(0, len(order), 256):
                    j = order[b : b + 256]
                    loss = mae(net(X[j], C[j]), j)  # mean absolute error where targets exist
                    opt.zero_grad()
                    loss.backward()
                    opt.step()
                if len(val_i):
                    net.eval()
                    with torch.no_grad():
                        v = float(mae(net(X[val_i], C[val_i]), val_i))
                    if v < best:
                        best = v
                        best_state = {k: t.clone() for k, t in net.state_dict().items()}
            if best_state is not None:
                net.load_state_dict(best_state)
            net.eval()
            self.nets_.append(net)
        self.net_ = self.nets_[0]
        return self

    def predict(self, history: pd.DataFrame, rows: pd.DataFrame) -> dict[int, np.ndarray]:
        """`history` must contain the days before each row (the sequence window)."""
        import torch

        history = history.sort_values(["city_code", "issue_date"])
        keys = set(zip(rows["city_code"], rows["issue_date"], strict=True))
        keep = pd.Series(
            [
                (c, d) in keys
                for c, d in zip(history["city_code"], history["issue_date"], strict=True)
            ],
            index=history.index,
        )
        x, idx = self._sequences(history, keep)
        cities = torch.tensor(self._city_ids(history.loc[idx, "city_code"]))
        with torch.no_grad():
            out = np.mean([n(torch.tensor(x), cities).numpy() for n in self.nets_], axis=0)
        if self.residual:
            out = out + self._anchor(history.loc[idx])[:, None]
        pred = np.expm1(out)
        # put the predictions back in the order of `rows`
        pos = {
            (c, d): i
            for i, (c, d) in enumerate(
                zip(history.loc[idx, "city_code"], history.loc[idx, "issue_date"], strict=True)
            )
        }
        order = [pos[(c, d)] for c, d in zip(rows["city_code"], rows["issue_date"], strict=True)]
        return {h: pred[order, k] for k, h in enumerate(HORIZONS)}


# ---------- combined -------------------------------------------------------------------

COMBINED = "combined"
COMBINED_FROM = ("lightgbm", "lstm")


def add_combined(long: pd.DataFrame) -> pd.DataFrame:
    """Append the average of LightGBM and the LSTM wherever both forecast the same city,
    issue day and lead day. `long` has one row per model (see backtest.to_long)."""
    keys = ["city_code", "issue_date", "target_date", "lead_day"]
    both = long[long["model"].isin(COMBINED_FROM)]
    if both["model"].nunique() < len(COMBINED_FROM):
        return long
    g = both.groupby(keys, as_index=False).agg(
        predicted_pm25=("predicted_pm25", "mean"), n=("model", "nunique")
    )
    g = g[g["n"] == len(COMBINED_FROM)].drop(columns="n")
    extra = both.drop_duplicates(keys).drop(columns=["model", "predicted_pm25"])
    g = g.merge(extra, on=keys).assign(model=COMBINED)[long.columns]
    return pd.concat([long, g], ignore_index=True)
