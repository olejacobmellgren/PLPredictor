"""python -m src.hypotheses --id 4 | --all | --report"""
from __future__ import annotations

import argparse
import json

import pandas as pd

from . import core
from .registry import REGISTRY


def run_one(hid: str, ctx: core.Ctx) -> None:
    spec = REGISTRY[hid]
    print(f"Hypothesis {spec.id}: {spec.title}", flush=True)
    from . import medium
    from . import short
    res, diag = {"medium": medium.run_medium, "short": short.run_short}.get(spec.window, core.run_spec)(spec, ctx)
    core.OUT_DIR.mkdir(parents=True, exist_ok=True)
    res.to_csv(core.OUT_DIR / f"results_h{hid}.csv", index=False)
    (core.OUT_DIR / f"diag_h{hid}.json").write_text(json.dumps(diag))
    s = core.summarize(res)
    print(f"  => n={s['n']}  delta={s['mean']:+.4f}  95%=[{s['lo']:+.4f}, {s['hi']:+.4f}]  seasons improved {s['seasons_improved']}/{s['seasons']}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--id"); ap.add_argument("--all", action="store_true"); ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        from .report import build_report
        build_report(); return
    ids = list(REGISTRY) if a.all else [a.id] if a.id else []
    if not ids:
        ap.error("give --id N, --all or --report")
    ctx = core.Ctx()
    for hid in ids:
        if hid not in REGISTRY:
            raise SystemExit(f"Hypothesis {hid} is not available yet: it is waiting for an approved data source or decision (see reports/hypothesis_plan.md).")
        run_one(hid, ctx)


if __name__ == "__main__":
    main()
