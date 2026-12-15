"""Retrieve forecasts sharing one valid time into atmos_sample_02."""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config
from utils import data_utils


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'valid_time', type=data_utils.parse_forecast_valid_time,
        help='UTC valid time, e.g. 20260101T0000Z or 2026-01-01T00:00Z',
    )
    parser.add_argument(
        '-e', '--exp-id', default='o-aa865',
        help='Run ID to retrieve (use o-aa562 for control)',
    )
    # parser.add_argument(
    #     '--source', choices=['mass', 'local'], default='mass',
    #     help='Data source: "mass" (moose server) or "local" (atmos_sample_01)',
    # )
    args = parser.parse_args()
    forecasts = data_utils.find_all_forecasts_for_time(args.valid_time)
    failures = []
    downloaded = 0
    skipped = 0
    get_from = 'local'

    for date_id, time_id in forecasts:
        existing = data_utils.find_forecast_file(args.exp_id, date_id, time_id)
        if existing is not None:
            print(f'Skip existing: {existing}', flush=True)
            skipped += 1
            continue

        destination = data_utils.forecast_file_for_sample(args.exp_id, date_id, time_id)
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        if get_from == 'mass':
            # Retrieve from moose server
            source = f'moose:/devfc/{args.exp_id}/field.pp/{destination.name}'
            print(f'Get {source} -> {destination}', flush=True)
            with tempfile.TemporaryDirectory(
                prefix='.retrieve-', dir=destination.parent,
            ) as staging_dir:
                try:
                    subprocess.run(['moo', 'get', '-v', source, f'{staging_dir}/'], check=True)
                except subprocess.CalledProcessError as error:
                    print(f'FAILED: {source} (moo exit {error.returncode})', file=sys.stderr)
                    failures.append(source)
                    continue
                staged_file = Path(staging_dir) / destination.name
                if not staged_file.is_file() or staged_file.stat().st_size == 0:
                    print(f'FAILED: moo did not produce a nonempty {destination.name}', file=sys.stderr)
                    failures.append(source)
                    continue
                staged_file.replace(destination)
                downloaded += 1
        else:
            # Copy from local atmos_sample_01
            source_file = config.data_dir / args.exp_id / 'atmos_sample_01' / date_id / destination.name
            print(f'Copy {source_file} -> {destination}', flush=True)
            if not source_file.is_file():
                print(f'FAILED: {source_file} not found', file=sys.stderr)
                failures.append(str(source_file))
                continue
            if source_file.stat().st_size == 0:
                print(f'FAILED: {source_file} is empty', file=sys.stderr)
                failures.append(str(source_file))
                continue
            # Copy file
            with tempfile.TemporaryDirectory(
                prefix='.copy-', dir=destination.parent,
            ) as staging_dir:
                staged_file = Path(staging_dir) / destination.name
                try:
                    subprocess.run(['cp', str(source_file), str(staged_file)], check=True)
                except subprocess.CalledProcessError as error:
                    print(f'FAILED: cp {source_file} (exit {error.returncode})', file=sys.stderr)
                    failures.append(str(source_file))
                    continue
                staged_file.replace(destination)
                downloaded += 1

    print(f'Downloaded: {downloaded}; already present: {skipped}; failed: {len(failures)}')
    if failures:
        print('Unavailable forecasts:', *failures, sep='\n  ', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
