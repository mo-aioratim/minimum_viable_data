#!/usr/bin/env bash
set -euo pipefail

module load scitools/default-current
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# Retrieve missing forecasts for every configured cyclone and experiment.
python - <<'PY'
import subprocess
import sys

from config import config, trop_cyclone_config

valid_times = sorted({case['valid_time'] for case in trop_cyclone_config.ALL_CASES.values()})
run_ids = list(dict.fromkeys(trop_cyclone_config.EXPERIMENTS.values()))
retrieval_script = config.project_dir / 'get_data' / 'get_forecast_at_time.py'
failures = []

for valid_time in valid_times:
    for run_id in run_ids:
        print(f'Retrieving {run_id} | valid time {valid_time}', flush=True)
        result = subprocess.run(
            [sys.executable, str(retrieval_script), valid_time, '-e', run_id],
            check=False,
        )
        if result.returncode != 0:
            print(
                f'FAILED: {run_id} at {valid_time} (exit {result.returncode})',
                file=sys.stderr,
            )
            failures.append((valid_time, run_id))

if failures:
    print('Retrievals with missing or failed forecasts:', file=sys.stderr)
    for valid_time, run_id in failures:
        print(f'  {run_id} | {valid_time}', file=sys.stderr)
    sys.exit(1)

print('All configured cyclone forecasts are available.', flush=True)
PY
