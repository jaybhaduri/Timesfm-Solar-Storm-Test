"""Download, freeze and load the OMNI2 hourly Dst snapshot."""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd

from .common import SNAPSHOT_DIR, sha256_file


def snapshot_path(cfg: dict) -> Path:
    d = cfg["data"]
    return SNAPSHOT_DIR / f"omni2_hourly_dst_kp_{d['first_year']}-{d['last_year']}.csv"


def _parse_year(text: str, cfg: dict) -> pd.DataFrame:
    d = cfg["data"]
    rows = []
    for line in text.splitlines():
        r = line.split()
        if len(r) < 51:
            continue
        rows.append((int(r[0]), int(r[1]), int(r[2]), int(r[38]), int(r[40])))
    df = pd.DataFrame(rows, columns=["year", "doy", "hour", "kp10", "dst"])
    df["time"] = (pd.to_datetime(df.year.astype(str)) + pd.to_timedelta(df.doy - 1, unit="D")
                  + pd.to_timedelta(df.hour, unit="h"))
    df["dst"] = df["dst"].where(df["dst"] != d["dst_fill"])
    df["kp10"] = df["kp10"].where(df["kp10"] != d["kp_fill"])
    return df[["time", "dst", "kp10"]]


def download(cfg: dict) -> pd.DataFrame:
    import requests
    d = cfg["data"]
    frames = []
    for y in range(d["first_year"], d["last_year"] + 1):
        r = requests.get(d["source_url_template"].format(year=y), timeout=120)
        r.raise_for_status()
        frames.append(_parse_year(r.text, cfg))
        print(f"  {y}: {len(frames[-1])} rows")
    return pd.concat(frames, ignore_index=True)


def build_snapshot(cfg: dict, force: bool = False, raw_dir: Path | None = None) -> tuple[Path, str]:
    """Pull once and hash. If raw_dir is given, parse already-downloaded yearly files
    (omni2_YYYY.dat) from there instead of the network."""
    path = snapshot_path(cfg)
    if path.exists() and not force:
        raise FileExistsError(f"{path} exists. The snapshot is frozen.")
    if raw_dir is None:
        df = download(cfg)
    else:
        d = cfg["data"]
        df = pd.concat([_parse_year((raw_dir / f"omni2_{y}.dat").read_text(), cfg)
                        for y in range(d["first_year"], d["last_year"] + 1)], ignore_index=True)
    df = df.sort_values("time").drop_duplicates("time")
    out = df.copy()
    out["time"] = out["time"].dt.strftime("%Y-%m-%dT%H:%M")
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, lineterminator="\n", float_format="%.0f")
    digest = sha256_file(path)
    path.with_suffix(".csv.sha256").write_text(f"{digest}  {path.name}\n")
    return path, digest


def load_dst(cfg: dict, path: Path | None = None) -> pd.Series:
    """Hourly Dst (nT) on a complete hourly calendar. Missing hours are NaN, never filled."""
    path = path or snapshot_path(cfg)
    df = pd.read_csv(path, parse_dates=["time"]).set_index("time").sort_index()
    idx = pd.date_range(df.index.min(), df.index.max(), freq="h")
    s = df["dst"].astype(float).reindex(idx)
    s.attrs["n_missing"] = int(s.isna().sum())
    s.attrs["last_observed"] = str(s.last_valid_index())
    return s


def synthetic_dst(cfg: dict, path: Path, seed: int = 0) -> Path:
    """Fake hourly Dst with storm-shaped dips at each configured event. Smoke tests only."""
    rng = np.random.default_rng(seed)
    d = cfg["data"]
    idx = pd.date_range(f"{d['first_year']}-01-01", f"{d['last_year']}-12-31 23:00", freq="h")
    x = np.zeros(len(idx))
    e = rng.normal(0, 1.5, len(idx))
    for i in range(1, len(idx)):
        x[i] = 0.97 * x[i - 1] + e[i]
    times = [pd.Timestamp(ev["min_time"]) for ev in cfg["events"]]
    times += [pd.Timestamp(f"{y}-{m:02d}-15T06:00") for y in range(1963, 2000, 2) for m in (5, 11)]
    for t in times:
        k = idx.get_loc(t)
        depth = rng.uniform(-300, -120)
        h = np.arange(-14, 200)
        shape = np.where(h < 0, depth * np.exp(-(h / 8.0) ** 2), depth * np.exp(-h / 30.0))
        lo, hi = k - 14, min(len(idx), k + 200)
        x[lo:hi] += shape[: hi - lo]
        x[k] = x[lo:hi].min()
    # the minimum must be exactly at min_time for the onset rule
    out = pd.DataFrame({"time": idx.strftime("%Y-%m-%dT%H:%M"), "dst": np.round(x), "kp10": 20})
    out.to_csv(path, index=False, lineterminator="\n", float_format="%.0f")
    return path
