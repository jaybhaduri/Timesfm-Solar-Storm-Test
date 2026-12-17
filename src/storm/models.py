"""Scenario generators: TimesFM 3.0 and 2.5 (ancestral sampling) and two baselines.

Every generator receives the identical input: the Dst history up to and including the last
conditioning hour, and returns an (n_paths, horizon) array of hourly Dst (nT).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LEVELS = np.round(np.arange(0.1, 1.0, 0.1), 1)  # 0.1 .. 0.9


# --------------------------------------------------------------------------- sampling
def invert_quantiles(q: np.ndarray, u: np.ndarray) -> np.ndarray:
    """Draw from a distribution given its deciles q (n, 9) at uniforms u (n,).
    Piecewise-linear inside [q10, q90]; linear extrapolation of the end segments to
    u=0 and u=1 in the tails."""
    q = np.sort(np.asarray(q, float), axis=1)
    lo = q[:, :1] - (q[:, 1:2] - q[:, :1])
    hi = q[:, -1:] + (q[:, -1:] - q[:, -2:-1])
    full = np.concatenate([lo, q, hi], axis=1)               # (n, 11)
    x = np.concatenate([[0.0], LEVELS, [1.0]])
    i = np.clip(np.searchsorted(x, u, side="right") - 1, 0, 9)
    x0, x1 = x[i], x[i + 1]
    y0 = np.take_along_axis(full, i[:, None], 1)[:, 0]
    y1 = np.take_along_axis(full, (i + 1)[:, None], 1)[:, 0]
    return y0 + (u - x0) / (x1 - x0) * (y1 - y0)


class AncestralSampler:
    """Turn any one-step decile forecaster into a path generator. No clipping (Dst is signed)."""
    name = "abstract"

    def next_deciles(self, contexts: np.ndarray) -> np.ndarray:   # (n, L) -> (n, 9)
        raise NotImplementedError

    def sample(self, history: np.ndarray, n_paths: int, horizon: int,
               rng: np.random.Generator, max_context: int) -> np.ndarray:
        ctx = np.tile(np.asarray(history, np.float32)[-max_context:], (n_paths, 1))
        paths = np.empty((n_paths, horizon), np.float32)
        for t in range(horizon):
            q = self.next_deciles(ctx)
            v = invert_quantiles(q, rng.random(n_paths))
            paths[:, t] = v
            ctx = np.concatenate([ctx[:, 1:], v[:, None].astype(np.float32)], axis=1)
        return paths


class TimesFM3(AncestralSampler):
    """TimesFM 3.0, univariate mode (primary model)."""
    name = "timesfm"

    def __init__(self, m: dict, revision: str):
        from timesfm3 import ModelConfig, TimesFM3Forecaster
        self.m = m
        self.model = TimesFM3Forecaster(ModelConfig(
            checkpoint_path=m["hf_repo"], revision=revision,
            per_core_batch_size=m["per_core_batch_size"]))
        if list(np.round(self.model.config.quantiles, 1)) != list(LEVELS):
            raise RuntimeError(f"Unexpected quantile levels {self.model.config.quantiles}")

    def next_deciles(self, contexts):
        outs = self.model.predict_batch(
            [c for c in contexts], horizon=1, return_quantiles=True,
            use_symmetric_averaging=self.m["use_symmetric_averaging"],
            make_positive=self.m["make_positive"], sort_quantiles=self.m["sort_quantiles"])
        return np.stack([o.quantiles[0] for o in outs])          # (n, 9)


class TimesFM25(AncestralSampler):
    """TimesFM 2.5 (secondary arm, outside the verdict)."""
    name = "timesfm25"

    def __init__(self, m: dict, revision: str):
        import timesfm
        self.model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(m["hf_repo"], revision=revision)
        self.model.compile(timesfm.ForecastConfig(
            max_context=m["max_context"], max_horizon=m["max_horizon"], normalize_inputs=True,
            use_continuous_quantile_head=True, force_flip_invariance=m["force_flip_invariance"],
            infer_is_positive=m["infer_is_positive"], fix_quantile_crossing=True,
            per_core_batch_size=m["per_core_batch_size"]))

    def next_deciles(self, contexts):
        _, qf = self.model.forecast(horizon=1, inputs=list(contexts))
        return np.asarray(qf)[:, 0, 1:10]          # index 0 is the mean


class MockForecaster(AncestralSampler):
    """Smoke-test stand-in: deciles of the last 28 hours. Never used in a real run."""
    name = "mock"

    def next_deciles(self, contexts):
        return np.quantile(contexts[:, -28:], LEVELS, axis=1).T


# --------------------------------------------------------------------------- baselines
def jump_diffusion(history: pd.Series, n_paths, horizon, rng, p) -> np.ndarray:
    """Mean-reverting jump-diffusion on Dst x (nT):
        dx_t = a + b x_t + sigma e_t + J_t,  J_t ~ compound Poisson(lam; N(muJ, sdJ)).
    Starts at the last conditioning value."""
    x = history.to_numpy()[-p["fit_window_hours"]:]
    dx, xl = np.diff(x), x[:-1]
    A = np.column_stack([np.ones_like(xl), xl])
    coef, *_ = np.linalg.lstsq(A, dx, rcond=None)
    resid = dx - A @ coef
    mad = 1.4826 * np.median(np.abs(resid - np.median(resid)))
    jumps = np.abs(resid - np.median(resid)) > p["jump_threshold_mad"] * max(mad, 1e-9)
    normal = resid[~jumps]
    sigma = normal.std(ddof=1) if len(normal) > 2 else resid.std(ddof=1)
    lam = jumps.mean()
    mu_j = resid[jumps].mean() if jumps.any() else 0.0
    sd_j = resid[jumps].std(ddof=1) if jumps.sum() > 1 else 0.0
    a, b = coef
    b = min(b, 0.0)           # no explosive drift
    xt = np.full(n_paths, float(x[-1]))
    out = np.empty((n_paths, horizon))
    for t in range(horizon):
        nj = rng.poisson(lam, n_paths)
        jump = rng.normal(mu_j * nj, sd_j * np.sqrt(nj))
        xt = xt + a + b * xt + sigma * rng.standard_normal(n_paths) + jump
        out[:, t] = xt
    return out


def analog_bootstrap(dst_all: pd.Series, history: pd.Series, n_paths, horizon, rng, p) -> np.ndarray:
    """Historical-analog block bootstrap. From 1963-1999 only: find the n_analogs start hours
    whose Dst level and 12-h change are closest to now (scaled by feature_scale_nT), draw
    n_paths of them with replacement, and return the next `horizon` hours of each, shifted by
    the level offset. Start hours need a complete 12 h before and `horizon` h after."""
    h = dst_all.loc[p["history_start"]:p["history_end"]]
    v = h.to_numpy()
    k = p["trend_hours"]
    n = len(v)
    idx = np.arange(k, n - horizon)
    # completeness: no NaN in [i-k, i+horizon]
    bad = np.isnan(v).astype(int)
    cs = np.concatenate([[0], np.cumsum(bad)])
    ok = (cs[idx + horizon + 1] - cs[idx - k]) == 0
    idx = idx[ok]
    level, trend = v[idx], v[idx] - v[idx - k]
    cur = history.to_numpy()
    c_level, c_trend = cur[-1], cur[-1] - cur[-1 - k]
    sc = p["feature_scale_nT"]
    dist = np.hypot((level - c_level) / sc, (trend - c_trend) / sc)
    near = idx[np.argsort(dist, kind="stable")[: p["n_analogs"]]]
    picks = near[rng.integers(0, len(near), n_paths)]
    out = np.stack([v[i + 1: i + 1 + horizon] + (c_level - v[i]) for i in picks])
    return out


BASELINES = ["jump_diffusion", "analog_bootstrap"]


def model_list(cfg: dict) -> list[str]:
    extra = ["timesfm25"] if cfg.get("model_secondary", {}).get("enabled") else []
    return ["timesfm", *BASELINES, *extra]
