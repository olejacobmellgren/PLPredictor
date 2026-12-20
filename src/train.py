"""Retrain the frozen setup on ALL finished matches and save it. Usage: python -m src.train"""
from __future__ import annotations

import datetime as dt
import json

import joblib

from . import config as C
from .evaluation import load_modelling_data
from .final_test import frozen_choices, make_main


def main() -> None:
    ch = frozen_choices()
    df = load_modelling_data(include_final=True)
    tr = df[df.season >= C.MIN_TRAIN_SEASON]
    model = make_main(ch).fit(tr)
    meta = {"trained_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "data_cutoff": str(tr.date.max().date()),
            "n_train_matches": int(len(tr)), "choices": ch}
    C.MODELS_DIR.mkdir(exist_ok=True)
    joblib.dump({"model": model, "meta": meta}, C.MODELS_DIR / "main_model.joblib")
    (C.MODELS_DIR / "main_model_meta.json").write_text(json.dumps(meta, indent=1))
    print(f"trained on {len(tr)} finished matches up to {meta['data_cutoff']} -> models/main_model.joblib")


if __name__ == "__main__":
    main()
