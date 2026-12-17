"""Stages: snapshot -> calibrate -> freeze -> generate -> score. Not pre-registered."""
from __future__ import annotations

import datetime as dt
import platform
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import data as D
from . import models as M
from . import topology as T
from .common import (FREEZE_DIR, OUT_DIR, H, all_runs, build_windows, check_complete, code_hash,
                     read_json, seed_for, sha256_file, write_json)


# --------------------------------------------------------------------------- helpers
def _inputs(cfg, s: pd.Series, w):
    smooth = cfg["topology"]["smooth_hours"]
    history = s.loc[:w.conditioning_end]
    prefix = history.to_numpy()[-(smooth - 1):]
    real = s.loc[w.forecast_dates].to_numpy()
    return history, prefix, real


# --------------------------------------------------------------------------- calibrate
def calibrate(cfg, s, windows) -> dict:
    """rho from E0, plus a per-run noise floor and tau. No model is involved."""
    tp = cfg["topology"]
    smooth, frac, eps = tp["smooth_hours"], tp["tau_fraction"], tp["persistence_eps_nT"]
    e0 = next(v for v in windows.values() if v["role"] == "calibration")
    w0 = e0["window"]
    _, prefix, real = _inputs(cfg, s, w0)
    h = cfg["generation"]["horizon_hours"]
    pre_dates = pd.date_range(w0.onset - h * H, w0.onset - H, freq="h")
    pre = s.loc[pre_dates].to_numpy()
    pre_prefix = s.loc[:pre_dates[0] - H].to_numpy()[-(smooth - 1):]
    real_fp = T.Fingerprint(real, prefix, smooth, eps)
    d = real_fp.distance(T.Fingerprint(pre, pre_prefix, smooth, eps))
    rho = frac * d / real_fp.range
    out = {"calibration_event": "E0", "onset": str(w0.onset), "tau_fraction": frac,
           "d_real_vs_pre_nT": d, "E0_window_range_nT": real_fp.range, "rho": rho, "runs": {}}
    for run in all_runs(cfg, windows):
        w = run["window"]
        _, prefix, real = _inputs(cfg, s, w)
        rng = np.random.default_rng(seed_for(cfg, run["run_id"], "noise_floor"))
        reps = T.noise_replicates(real, s.loc[w.baseline_dates].to_numpy(),
                                  tp["noise_floor_replicates"], rng)
        fp = T.Fingerprint(real, prefix, smooth, eps)
        floor = float(np.quantile(T.distances_to(fp, reps, prefix, smooth, eps),
                                  tp["noise_floor_quantile"]))
        rel = rho * fp.range
        out["runs"][run["run_id"]] = {"window_range_nT": fp.range, "tau_relative": rel,
                                      "noise_floor": floor, "tau": max(rel, floor)}
    write_json(FREEZE_DIR / "thresholds.json", out)
    return out


# --------------------------------------------------------------------------- freeze
def resolve_model(m: dict) -> dict:
    from huggingface_hub import HfApi, hf_hub_download
    rev = HfApi().model_info(m["hf_repo"], revision=m["hf_revision"] or "main").sha
    path = hf_hub_download(m["hf_repo"], m["weights_file"], revision=rev)
    return {"hf_repo": m["hf_repo"], "hf_revision": rev, "weights_sha256": sha256_file(Path(path)),
            "weights_path_at_freeze": path}


def sample_status(w, release: pd.Timestamp) -> str:
    if w.forecast_dates[-1] < release:
        return "possibly in-sample (event predates release; training cutoff unpublished)"
    if w.onset > release:
        return "out-of-sample (event after release)"
    return "partly overlaps release"


def freeze(cfg, s, skip_model=False) -> dict:
    snap = D.snapshot_path(cfg)
    snap_sha = sha256_file(snap)
    recorded = snap.with_suffix(".csv.sha256")
    if recorded.exists() and recorded.read_text().split()[0] != snap_sha:
        raise RuntimeError("Snapshot hash does not match its .sha256 file.")
    windows = build_windows(cfg, s)
    check_complete(cfg, s, windows)
    thresholds = calibrate(cfg, s, windows)
    if skip_model:
        model = {"skipped": True}
    else:
        model = resolve_model(cfg["model"])
        if cfg.get("model_secondary", {}).get("enabled"):
            model["secondary"] = resolve_model(cfg["model_secondary"])
    rel3 = pd.Timestamp(cfg["model"]["public_release_date"])
    rel25 = pd.Timestamp(cfg["model_secondary"]["public_release_date"])
    events = []
    for v in windows.values():
        w = v["window"]
        events.append({
            "id": v["run_id"], "role": v["role"], "name": v["name"], "min_time": v["min_time"],
            "onset": str(w.onset),
            "dst_min_nT": float(s.loc[w.forecast_dates[0] - 24 * H: w.forecast_dates[-1]].min())
            if v["role"] != "calibration" else float(s.loc[pd.Timestamp(v["min_time"])]),
            "conditioning": [str(w.onset), str(w.conditioning_end)],
            "forecast_window": [str(w.forecast_dates[0]), str(w.forecast_dates[-1])],
            "sample_status_timesfm3": "calibration only" if v["role"] == "calibration"
            else sample_status(w, rel3),
            "sample_status_timesfm25": "calibration only" if v["role"] == "calibration"
            else sample_status(w, rel25)})
    chash, files = code_hash()
    reg = {
        "frozen_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "pre_registered": False,
        "note": "Frozen locally before any forecast was generated; NOT deposited with an "
                "external registry.",
        "study": cfg["study"],
        "data": {"snapshot_file": snap.name, "snapshot_sha256": snap_sha,
                 "missing_hours_not_imputed": s.attrs.get("n_missing", 0),
                 "last_observed_hour": s.attrs.get("last_observed")},
        "model": model,
        "events": events,
        "runs": [{"run_id": r["run_id"], "event": r["event"], "role": r["role"]}
                 for r in all_runs(cfg, windows)],
        "thresholds": thresholds,
        "criteria": cfg["criteria"],
        "code_sha256": chash,
        "code_files": files,
        "no_forecast_run_before_freeze": not any((OUT_DIR / "paths").glob("*.npy")),
    }
    write_json(FREEZE_DIR / "freeze.json", reg)
    return reg


# --------------------------------------------------------------------------- guard
def guard(cfg, smoke=False) -> dict:
    reg_path = FREEZE_DIR / "freeze.json"
    if not reg_path.exists():
        raise SystemExit("No frozen record. Run `freeze` first.")
    reg = read_json(reg_path)
    problems = []
    chash, files = code_hash()
    if chash != reg["code_sha256"]:
        changed = sorted(set(files.items()) ^ set(reg["code_files"].items()))
        problems.append(f"method files changed since freeze: {sorted({c[0] for c in changed})}")
    if sha256_file(D.snapshot_path(cfg)) != reg["data"]["snapshot_sha256"]:
        problems.append("data snapshot changed since freeze")
    if problems:
        raise SystemExit("REFUSING TO RUN:\n  - " + "\n  - ".join(problems))
    return reg


# --------------------------------------------------------------------------- generate
def generate(cfg, s, smoke=False, out_dir: Path = OUT_DIR) -> None:
    reg = guard(cfg, smoke)
    paths_dir = out_dir / "paths"
    paths_dir.mkdir(parents=True, exist_ok=True)
    g = cfg["generation"]
    windows = build_windows(cfg, s)
    info = {"started_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "host": platform.node(), "python": platform.python_version(), "smoke": smoke,
            "pre_registered": False}
    models = M.model_list(cfg)
    samplers = {}
    if smoke:
        samplers = {k: M.MockForecaster() for k in models if k.startswith("timesfm")}
    else:
        import torch
        from huggingface_hub import hf_hub_download
        for key, sect, rec, cls in [("timesfm", "model", reg["model"], M.TimesFM3),
                                    ("timesfm25", "model_secondary",
                                     reg["model"].get("secondary"), M.TimesFM25)]:
            if key not in models:
                continue
            m = cfg[sect]
            wpath = hf_hub_download(m["hf_repo"], m["weights_file"], revision=rec["hf_revision"])
            if sha256_file(Path(wpath)) != rec["weights_sha256"]:
                raise SystemExit(f"{key}: weights differ from the frozen hash.")
            samplers[key] = cls(m, rec["hf_revision"])
        from importlib.metadata import version
        info.update(torch=torch.__version__, cuda=torch.cuda.is_available(),
                    gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                    timesfm_package=version("timesfm"),
                    per_core_batch_size={"timesfm": cfg["model"]["per_core_batch_size"],
                                         "timesfm25": cfg["model_secondary"]["per_core_batch_size"]})
    timings = {}
    for run in all_runs(cfg, windows):
        w = run["window"]
        history, *_ = _inputs(cfg, s, w)
        for model in models:
            f = paths_dir / f"{run['run_id']}__{model}.npy"
            if f.exists():
                raise SystemExit(f"{f.name} already exists; outputs are sealed, not regenerated.")
            rng = np.random.default_rng(seed_for(cfg, run["run_id"], model))
            t0 = time.time()
            if model in samplers:
                sect = "model" if model == "timesfm" else "model_secondary"
                p = samplers[model].sample(history.to_numpy(), g["n_paths"], g["horizon_hours"],
                                           rng, cfg[sect]["max_context"])
            elif model == "jump_diffusion":
                p = M.jump_diffusion(history, g["n_paths"], g["horizon_hours"], rng,
                                     cfg["baselines"]["jump_diffusion"])
            else:
                p = M.analog_bootstrap(s, history, g["n_paths"], g["horizon_hours"], rng,
                                       cfg["baselines"]["analog_bootstrap"])
            np.save(f, p.astype(np.float32))
            timings[f.name] = round(time.time() - t0, 2)
            print(f"  {f.name}: {p.shape} in {timings[f.name]}s", flush=True)
            manifest = {q.name: sha256_file(q) for q in sorted(paths_dir.glob("*.npy"))}
            (out_dir / "MANIFEST.sha256").write_text(
                "".join(f"{h}  paths/{n}\n" for n, h in manifest.items()))
    info["finished_utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    info["seconds"] = timings
    info["freeze_code_sha256"] = reg["code_sha256"]
    write_json(out_dir / "generation_log.json", info)


# --------------------------------------------------------------------------- score
def score(cfg, s, smoke=False, out_dir: Path = OUT_DIR) -> dict:
    reg = guard(cfg, smoke)
    for line in (out_dir / "MANIFEST.sha256").read_text().splitlines():
        h, rel = line.split("  ")
        if sha256_file(out_dir / rel) != h:
            raise SystemExit(f"Sealed output {rel} was modified after generation.")
    c = cfg["criteria"]
    lo, hi = c["P2_band"]
    s1lo, s1hi = c["S1_band"]
    s5lo, s5hi = c["S5_band"]
    smooth, eps = cfg["topology"]["smooth_hours"], cfg["topology"]["persistence_eps_nT"]
    windows = build_windows(cfg, s)
    taus = reg["thresholds"]["runs"]
    results = {}
    for run in all_runs(cfg, windows):
        w = run["window"]
        _, prefix, real = _inputs(cfg, s, w)
        tau = taus[run["run_id"]]["tau"]
        real_fp = T.Fingerprint(real, prefix, smooth, eps)
        real_half = T.half_recovery_hour(T.prepare(real, prefix, smooth))
        real_min = float(real.min())
        r = {"run": {k: run[k] for k in ("run_id", "event", "role", "name")}, "tau": tau,
             "real_half_recovery_hour": real_half, "real_window_min_nT": real_min, "models": {}}
        for model in M.model_list(cfg):
            p = np.load(out_dir / "paths" / f"{run['run_id']}__{model}.npy").astype(float)
            d = T.distances_to(real_fp, p, prefix, smooth, eps)
            band_lo, band_hi = np.quantile(p, [lo, hi], axis=0)
            inside = (real >= band_lo) & (real <= band_hi)
            half = np.array([T.half_recovery_hour(T.prepare(x, prefix, smooth)) for x in p])
            h_lo, h_hi = np.quantile(half, [s1lo, s1hi])
            pmin = p.min(axis=1)
            m_lo, m_hi = np.quantile(pmin, [s5lo, s5hi])
            med = np.median(p, axis=0)
            r["models"][model] = {
                "P1_shape_share": float((d <= tau).mean()),
                "P1_median_distance_nT": float(np.median(d)),
                "P2_hours_inside_share": float(inside.mean()),
                "S1_range_hours": [float(h_lo), float(h_hi)],
                "S1_met": bool(h_lo <= real_half <= h_hi),
                "S5_min_range_nT": [float(m_lo), float(m_hi)],
                "S5_met": bool(m_lo <= real_min <= m_hi),
                "median_abs_error_nT": float(np.mean(np.abs(med - real))),
                "median_path": np.median(p, axis=0).round(1).tolist(),
                "band_lo": band_lo.round(1).tolist(), "band_hi": band_hi.round(1).tolist(),
            }
        t = r["models"]["timesfm"]
        jd, ab = (r["models"][k] for k in M.BASELINES)
        r["P1_met"] = t["P1_shape_share"] >= c["P1_min_share"]
        r["P2_met"] = t["P2_hours_inside_share"] >= c["P2_min_share_hours"]
        r["P3_met"] = all(t[k] > o[k] for o in (jd, ab)
                          for k in ("P1_shape_share", "P2_hours_inside_share"))
        r["P123_met"] = r["P1_met"] and r["P2_met"] and r["P3_met"]
        if "timesfm25" in r["models"]:
            s2 = r["models"]["timesfm25"]
            r["secondary_timesfm25"] = {
                "P1_met": s2["P1_shape_share"] >= c["P1_min_share"],
                "P2_met": s2["P2_hours_inside_share"] >= c["P2_min_share_hours"],
                "P3_met": all(s2[k] > o[k] for o in (jd, ab)
                              for k in ("P1_shape_share", "P2_hours_inside_share")),
            }
            r["secondary_timesfm25"]["P123_met"] = all(
                r["secondary_timesfm25"][k] for k in ("P1_met", "P2_met", "P3_met"))
        r["real"] = real.round(1).tolist()
        r["dates"] = [str(x) for x in w.forecast_dates]
        results[run["run_id"]] = r
    e4 = results["E4"]
    s3_ids = [e["id"] for e in cfg["events"] if e["role"] == "robustness"]
    s3_n = sum(results[e]["P123_met"] for e in s3_ids)
    s3 = s3_n >= c["S3_min_events"]
    verdict = ("PASS" if e4["P123_met"] and s3 else
               "PARTIAL" if e4["P123_met"] != s3 else "FAIL")
    summary = {
        "verdict": verdict,
        "verdict_model": "TimesFM 3.0",
        "E4": {k: e4[k] for k in ("P1_met", "P2_met", "P3_met", "P123_met")},
        "S1_E4_met": e4["models"]["timesfm"]["S1_met"],
        "S5_E4_met": e4["models"]["timesfm"]["S5_met"],
        "S3": {"events": s3_ids, "events_met": s3_n, "met": s3,
               "per_event": {e: results[e]["P123_met"] for e in s3_ids}},
        "sample_status": {e["id"]: {"timesfm3": e["sample_status_timesfm3"],
                                    "timesfm25": e["sample_status_timesfm25"]}
                          for e in reg["events"]},
        "smoke": smoke,
        "pre_registered": False,
    }
    if "timesfm25" in M.model_list(cfg):
        summary["secondary_timesfm25"] = {
            "note": "secondary arm; outside the verdict",
            "per_run": {k: results[k]["secondary_timesfm25"] for k in results}}
    write_json(out_dir / "scores.json", {"summary": summary, "runs": results})
    from .report import write_report
    write_report(cfg, reg, summary, results, out_dir)
    return summary
