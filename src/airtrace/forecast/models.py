"""The forecasting models. All predict observed PM2.5 on D+1 and D+2.

* Persistence (baseline): tomorrow = today. Simple, and hard to beat for PM2.5.
* LightGBM: gradient-boosted decision trees on the tabular features.
* LSTM: a recurrent neural network that reads the last 14 days of features as a sequence.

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

    def __init__(self, window: int = 14, hidden: int = 64, epochs: int = 40, lr: float = 1e-3):
        self.window, self.hidden, self.epochs, self.lr = window, hidden, epochs, lr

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

        class Net(nn.Module):
            def __init__(self, hidden):
                super().__init__()
                self.city = nn.Embedding(n_cities + 1, 4)
                self.lstm = nn.LSTM(n_features + 4, hidden, batch_first=True)
                self.head = nn.Sequential(
                    nn.Linear(hidden, 32), nn.ReLU(), nn.Linear(32, len(HORIZONS))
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
        y = np.log1p(train.loc[idx, [f"y_{h}" for h in HORIZONS]].to_numpy(dtype="float64"))
        mask = ~np.isnan(y)
        y = np.nan_to_num(y)
        city = self._city_ids(train.loc[idx, "city_code"])

        self.net_ = self._net(x.shape[2], len(self.city_index_))
        opt = torch.optim.Adam(self.net_.parameters(), lr=self.lr)
        X, Y, M = torch.tensor(x), torch.tensor(y, dtype=torch.float32), torch.tensor(mask)
        C = torch.tensor(city)
        self.net_.train()
        for _ in range(self.epochs):
            order = torch.randperm(len(X))
            for b in range(0, len(X), 256):
                j = order[b : b + 256]
                pred = self.net_(X[j], C[j])
                # mean absolute error, only where the target exists
                loss = (torch.abs(pred - Y[j]) * M[j]).sum() / M[j].sum().clamp(min=1)
                opt.zero_grad()
                loss.backward()
                opt.step()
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
        self.net_.eval()
        with torch.no_grad():
            out = self.net_(
                torch.tensor(x), torch.tensor(self._city_ids(history.loc[idx, "city_code"]))
            )
        pred = np.expm1(out.numpy())
        # put the predictions back in the order of `rows`
        pos = {
            (c, d): i
            for i, (c, d) in enumerate(
                zip(history.loc[idx, "city_code"], history.loc[idx, "issue_date"], strict=True)
            )
        }
        order = [pos[(c, d)] for c, d in zip(rows["city_code"], rows["issue_date"], strict=True)]
        return {h: pred[order, k] for k, h in enumerate(HORIZONS)}
