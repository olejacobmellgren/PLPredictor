#!/usr/bin/env bash
# Creates .venv and makes XGBoost loadable on an arm64 Mac WITHOUT Homebrew's libomp, by pointing the
# venv's libxgboost at the arm64 libomp that scikit-learn bundles. Safe to re-run.
set -euo pipefail
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
if [[ "$(uname -s)" == "Darwin" ]] && ! .venv/bin/python -c "import xgboost" 2>/dev/null; then
  X=$(ls -d "$PWD"/.venv/lib/python3.*/site-packages/xgboost)
  S=$(ls -d "$PWD"/.venv/lib/python3.*/site-packages/sklearn/.dylibs)
  install_name_tool -add_rpath "$S" "$X/lib/libxgboost.dylib"
  codesign --force -s - "$X/lib/libxgboost.dylib"
fi
.venv/bin/python -c "import xgboost; print('xgboost', xgboost.__version__, 'OK')"
