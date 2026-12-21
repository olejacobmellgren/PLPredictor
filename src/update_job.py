"""'Update now' pipeline, run by the dashboard (in a separate process) or from the command line: python -m src.update_job

Steps reuse the existing code and never retrain the model:
  1 update_data (results, odds, FPL)  2 data_report (rebuild processed tables)  3 features  4 sync results into the database
  5 predict --next-round (writes predictions + lineups to the database; this is the ONLY step that may call the lineup API).
A lock file stops two updates running at once; progress goes to a small JSON file the dashboard polls. A failed step stops the run
and leaves the last good data untouched."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

from . import config as C

STATUS = C.UPDATE_LOCK.parent / "update_status.json"
STEPS = [("Downloading results and odds", ["-m", "src.update_data"]), ("Rebuilding data tables", ["-m", "src.data_report"]), ("Building features", ["-m", "src.features"]),
         ("Saving results to the database", ["-m", "src.import_history", "--sync-only"]), ("Fetching bookmaker odds (optional)", ["-m", "src.odds_fixtures"], True),
         ("Predicting upcoming matches (and checking lineups)", ["-m", "src.predict", "--next-round"]),
         ("Running the challenger model (optional)", ["-m", "src.challenger"], True)]
LOCK_MAX_AGE_S = 20 * 60


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0); return True
    except OSError:
        return False


def running() -> bool:
    """True if an update is in progress. A lock whose process is gone, or older than 20 minutes, counts as stale."""
    try:
        d = json.loads(C.UPDATE_LOCK.read_text())
    except (OSError, ValueError):
        return False
    if _alive(int(d.get("pid", 0))) and time.time() - d.get("t", 0) < LOCK_MAX_AGE_S:
        return True
    C.UPDATE_LOCK.unlink(missing_ok=True)
    return False


def acquire() -> bool:
    C.UPDATE_LOCK.parent.mkdir(parents=True, exist_ok=True)
    if running():
        return False
    try:
        fd = os.open(C.UPDATE_LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)       # atomic: only one starter wins
    except FileExistsError:
        return False
    with os.fdopen(fd, "w") as f:
        json.dump({"pid": os.getpid(), "t": time.time()}, f)
    return True


def status() -> dict:
    try:
        return json.loads(STATUS.read_text())
    except (OSError, ValueError):
        return {}


def _write(**kw) -> None:
    STATUS.write_text(json.dumps({**status(), **kw}))


def start_background() -> bool:
    """Start the update as a detached process. False if one is already running."""
    if running():
        return False
    subprocess.Popen([sys.executable, "-m", "src.update_job"], cwd=C.ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    time.sleep(0.4)
    return True


def run() -> int:
    if not acquire():
        print("An update is already running."); return 2
    try:
        _write(state="running", started=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), step=0, total=len(STEPS), message="Starting", error=None, warning=None, finished=None)
        warn = None
        for i, (msg, args, *opt) in enumerate(STEPS, 1):
            _write(step=i, message=msg)
            r = subprocess.run([sys.executable, *args], cwd=C.ROOT, capture_output=True, text=True)
            if r.returncode != 0 and opt and opt[0]:                         # optional step: note it and carry on
                warn = f"'{msg}' failed; that part may be missing or old."
                continue
            if r.returncode != 0:
                tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["no details"]
                _write(state="failed", error=f"'{msg}' failed: {tail[0][:200]}. Showing the last good data.", finished=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
                return 1
        _write(state="done", message="Done", warning=warn, finished=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        return 0
    finally:
        C.UPDATE_LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(run())
