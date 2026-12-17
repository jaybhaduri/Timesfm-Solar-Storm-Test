"""CLI: python -m storm {snapshot,calibrate,freeze,check,generate,score,smoke}"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from . import common, data, pipeline


def main(argv=None):
    ap = argparse.ArgumentParser(prog="storm")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot", help="download and hash the OMNI2 snapshot")
    s.add_argument("--force", action="store_true")
    s.add_argument("--raw-dir", type=Path, help="parse already-downloaded omni2_YYYY.dat files")
    sub.add_parser("freeze", help="derive onsets, calibrate thresholds, hash data/code/weights")
    f = sub.choices["freeze"]
    f.add_argument("--skip-model", action="store_true", help="dry run without weights")
    sub.add_parser("check", help="verify the freeze guard passes")
    sub.add_parser("generate", help="generate sealed scenario sets")
    sub.add_parser("score", help="score sealed outputs and write the report")
    sub.add_parser("smoke", help="end-to-end run on synthetic data with a mock model")
    a = ap.parse_args(argv)
    cfg = common.load_config()

    if a.cmd == "snapshot":
        path, digest = data.build_snapshot(cfg, force=a.force, raw_dir=a.raw_dir)
        print(f"snapshot: {path}\nsha256:   {digest}")
    elif a.cmd == "freeze":
        reg = pipeline.freeze(cfg, data.load_dst(cfg), skip_model=a.skip_model)
        print(json.dumps({k: reg[k] for k in ("frozen_at_utc", "code_sha256", "model")}, indent=2))
    elif a.cmd == "check":
        pipeline.guard(cfg)
        print("Freeze guard passed.")
    elif a.cmd == "generate":
        pipeline.generate(cfg, data.load_dst(cfg))
    elif a.cmd == "score":
        print(json.dumps(pipeline.score(cfg, data.load_dst(cfg)), indent=2))
    elif a.cmd == "smoke":
        run_smoke(cfg)


def run_smoke(cfg):
    """Runs every stage in a temp copy, on synthetic data, with a mock forecaster."""
    tmp = Path(tempfile.mkdtemp(prefix="storm-smoke-"))
    snap = tmp / "snapshot.csv"
    data.synthetic_dst(cfg, snap)
    fr_dir, out_dir = tmp / "freeze", tmp / "outputs"
    orig = (common.FREEZE_DIR, pipeline.FREEZE_DIR, pipeline.OUT_DIR, data.snapshot_path)
    try:
        common.FREEZE_DIR = pipeline.FREEZE_DIR = fr_dir
        pipeline.OUT_DIR = out_dir
        data.snapshot_path = lambda _cfg: snap
        pipeline.D.snapshot_path = data.snapshot_path
        s = data.load_dst(cfg, snap)
        pipeline.freeze(cfg, s, skip_model=True)
        pipeline.generate(cfg, s, smoke=True, out_dir=out_dir)
        summary = pipeline.score(cfg, s, smoke=True, out_dir=out_dir)
        print(json.dumps(summary, indent=2)[:3000])
        print(f"smoke outputs in {tmp}")
    finally:
        common.FREEZE_DIR, pipeline.FREEZE_DIR, pipeline.OUT_DIR, data.snapshot_path = orig
    return tmp


if __name__ == "__main__":
    main()
