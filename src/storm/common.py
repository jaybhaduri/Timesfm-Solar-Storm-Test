"""Shared paths, config loading, hashing and window helpers (hourly)."""
from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "protocol.toml"
SNAPSHOT_DIR = ROOT / "data" / "snapshot"
FREEZE_DIR = ROOT / "freeze"
OUT_DIR = ROOT / "outputs"
# Files whose content defines the method. Hashed at freeze, re-checked before generate/score.
HASHED_TREES = ["src", "config", "scripts", "requirements.txt"]
H = pd.Timedelta(hours=1)


def load_config() -> dict:
    with open(CONFIG, "rb") as f:
        return tomllib.load(f)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def code_hash(root: Path = ROOT) -> tuple[str, dict]:
    """Deterministic hash over every method-defining file (path + content)."""
    files: dict[str, str] = {}
    for entry in HASHED_TREES:
        p = root / entry
        paths = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file())
        for q in paths:
            if "__pycache__" in q.parts or q.suffix == ".pyc":
                continue
            files[q.relative_to(root).as_posix()] = sha256_file(q)
    h = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    return h, files


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=False, default=str) + "\n", encoding="utf-8")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class EventWindow:
    """Hour arithmetic for one run. Hour 0 = onset."""
    run_id: str
    onset: pd.Timestamp
    conditioning_hours: int
    horizon_hours: int
    baseline_hours: int

    @property
    def conditioning_end(self) -> pd.Timestamp:           # inclusive
        return self.onset + self.conditioning_hours * H

    @property
    def conditioning_dates(self) -> pd.DatetimeIndex:
        return pd.date_range(self.onset, self.conditioning_end, freq="h")

    @property
    def forecast_dates(self) -> pd.DatetimeIndex:
        return pd.date_range(self.conditioning_end + H, periods=self.horizon_hours, freq="h")

    @property
    def baseline_dates(self) -> pd.DatetimeIndex:
        return pd.date_range(self.onset - self.baseline_hours * H, self.onset - H, freq="h")


def derive_onset(cfg: dict, s: pd.Series, min_time: str) -> pd.Timestamp:
    """First hour of the contiguous run of Dst <= threshold containing the minimum hour."""
    r = cfg["events_rule"]
    t_min = pd.Timestamp(min_time)
    half = r["min_check_half_window_hours"]
    win = s.loc[t_min - half * H: t_min + half * H]
    if win.isna().any():
        raise RuntimeError(f"missing Dst near {min_time}")
    if s.loc[t_min] != win.min():
        raise RuntimeError(f"{min_time} is not the Dst minimum within +-{half} h "
                           f"(min is {win.min()} at {win.idxmin()})")
    thr = r["onset_threshold_nT"]
    t = t_min
    while s.loc[t - H] <= thr:
        t -= H
        if pd.isna(s.loc[t - H]):
            raise RuntimeError(f"missing Dst while deriving onset for {min_time}")
    return t


def build_windows(cfg: dict, s: pd.Series) -> dict[str, dict]:
    """Every event and every run, with its derived onset. Runs = scored events + sensitivity."""
    g = cfg["generation"]
    mk = lambda rid, onset: EventWindow(rid, onset, g["conditioning_hours"],
                                        g["horizon_hours"], g["baseline_hours"])
    out = {}
    onsets = {}
    for ev in cfg["events"]:
        onsets[ev["id"]] = derive_onset(cfg, s, ev["min_time"])
        out[ev["id"]] = {"run_id": ev["id"], "event": ev["id"], "role": ev["role"],
                         "name": ev["name"], "min_time": ev["min_time"],
                         "window": mk(ev["id"], onsets[ev["id"]])}
    for sv in cfg.get("sensitivity", []):
        base = onsets[sv["base"]]
        out[sv["id"]] = {"run_id": sv["id"], "event": sv["base"], "role": "sensitivity",
                         "name": f"{sv['base']} onset shifted {sv['shift_hours']:+d} h",
                         "min_time": out[sv["base"]]["min_time"],
                         "window": mk(sv["id"], base + sv["shift_hours"] * H)}
    return out


def all_runs(cfg: dict, windows: dict) -> list[dict]:
    """Forecast runs (everything except the calibration event)."""
    return [v for v in windows.values() if v["role"] != "calibration"]


def check_complete(cfg: dict, s: pd.Series, windows: dict) -> None:
    """No imputation: every hour a run reads must be observed."""
    need = max(cfg["baselines"]["jump_diffusion"]["fit_window_hours"],
               cfg["model"]["max_context"], cfg["generation"]["baseline_hours"])
    for v in windows.values():
        w = v["window"]
        end = w.forecast_dates[-1] if v["role"] != "calibration" else w.forecast_dates[-1]
        span = s.loc[w.onset - need * H: end]
        if span.isna().any():
            raise RuntimeError(f"{w.run_id}: {int(span.isna().sum())} missing Dst hours in its "
                               f"required span {span.index[0]} .. {span.index[-1]}")


def seed_for(cfg: dict, run_id: str, model: str) -> np.random.SeedSequence:
    tag = int(hashlib.sha256(f"{run_id}|{model}".encode()).hexdigest()[:8], 16)
    return np.random.SeedSequence([cfg["study"]["base_seed"], tag])
