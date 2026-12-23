#!/usr/bin/env python
"""Save cyclone minimum pressures and distances by experiment and lead time.

Read retrieved atmos_sample_02 forecasts and IBTrACS observations, then write one
CSV per configured cyclone case from CASES and CASES_START. Existing CSVs are
skipped; delete a case's CSV before running to recalculate it.

Example usage:
    python calc/calc_pressure_min_by_lead.py
    python calc/calc_pressure_min_by_lead.py --case koto
"""

import argparse
import csv
import sys
import time
from pathlib import Path

import iris
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import config, trop_cyclone_config
from utils import data_utils


def distance_km(lat1, lon1, lat2, lon2):
    """Haversine distance between two points in km."""
    from math import radians, cos, sin, asin, sqrt

    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    r = 6371
    return c * r


def get_observed_data_at_valid_time(ibtracs_file, storm_id, valid_time):
    """Return exact-time IBTrACS USA pressure and position, or three Nones."""
    target_iso = valid_time.strftime('%Y-%m-%d %H:%M:%S')
    with Path(ibtracs_file).open('r', encoding='utf-8-sig') as source:
        for row in csv.DictReader(source):
            if row['SID'].strip() == storm_id and row['ISO_TIME'].strip() == target_iso:
                pressure = row['USA_PRES'].strip()
                if pressure and pressure != '-999':
                    return (
                        float(pressure),
                        float(row['USA_LAT'].strip()),
                        float(row['USA_LON'].strip()),
                    )
    return None, None, None


def find_minimum_in_region(pressure_cube, extent):
    """Return minimum pressure and its latitude/longitude within the extent."""
    if extent is None:
        sub_cube = pressure_cube
    else:
        west, east, south, north = extent
        sub_cube = pressure_cube.intersection(
            latitude=(south, north), longitude=(west, east),
        )
    min_idx = np.unravel_index(np.nanargmin(sub_cube.data), sub_cube.data.shape)
    min_lat = float(sub_cube.coord('latitude').points[min_idx[0]])
    min_lon = float(sub_cube.coord('longitude').points[min_idx[1]])
    min_pres = float(
        sub_cube.extract(iris.Constraint(latitude=min_lat, longitude=min_lon)).data.item()
    )
    return min_pres, min_lat, min_lon


def compute_pressure_data_for_cyclone(case_key, case_info, all_experiments):
    """Calculate per-forecast rows, recording missing forecasts as NaN."""
    valid_time = data_utils.parse_forecast_valid_time(case_info['valid_time'])
    track = case_info['track']
    observed_pres, obs_lat, obs_lon = get_observed_data_at_valid_time(
        config.project_dir / track['file'], track['sid'], valid_time,
    )
    if observed_pres is None:
        print(f'  No observed data at valid time for {case_key}; writing an empty CSV', flush=True)
        return []

    forecasts = data_utils.find_all_forecasts_for_time(valid_time)
    rows = []
    for exp_name, exp_id in all_experiments.items():
        print(f'  Loading {exp_name} ({exp_id})...', flush=True)
        for i, (date_id, time_id) in enumerate(forecasts, start=1):
            print(f'    [{i}/{len(forecasts)}] Lead time {int(time_id)}h...', flush=True)
            try:
                pressure = data_utils.load_forecast_field(
                    exp_id, date_id, time_id, 'air_pressure_at_sea_level', units='hPa',
                )
            except FileNotFoundError as error:
                print(f'  Warning: {error}', flush=True)
                min_pres = min_lat = min_lon = dist_km = np.nan
            else:
                min_pres, min_lat, min_lon = find_minimum_in_region(
                    pressure, case_info.get('extent'),
                )
                dist_km = distance_km(obs_lat, obs_lon, min_lat, min_lon)
            rows.append({
                'case': case_key,
                'valid_time': case_info['valid_time'],
                'experiment': exp_name,
                'exp_id': exp_id,
                'initialization': date_id,
                'lead_time_hours': int(time_id),
                'observed_pressure_hpa': observed_pres,
                'observed_lat': obs_lat,
                'observed_lon': obs_lon,
                'pressure_min': min_pres,
                'min_lat': min_lat,
                'min_lon': min_lon,
                'distance_km': dist_km,
            })
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--case', choices=trop_cyclone_config.ALL_CASES,
        help='Calculate one configured cyclone from either set; omit to calculate both sets',
    )
    args = parser.parse_args()
    cases = (
        [(args.case, trop_cyclone_config.ALL_CASES[args.case])]
        if args.case is not None else list(trop_cyclone_config.ALL_CASES.items())
    )
    output_dir = config.plot_root / 'data' / 'atmos_sample_02' / 'pressure_min_by_lead'
    output_dir.mkdir(parents=True, exist_ok=True)
    columns = [
        'case', 'valid_time', 'experiment', 'exp_id', 'initialization', 'lead_time_hours',
        'observed_pressure_hpa', 'observed_lat', 'observed_lon',
        'pressure_min', 'min_lat', 'min_lon', 'distance_km',
    ]
    for case_idx, (case_key, case_info) in enumerate(cases, start=1):
        start = time.time()
        print(f'[{case_idx}/{len(cases)}] Processing {case_key}...', flush=True)
        output_file = output_dir / f'{case_key}.csv'
        if output_file.is_file():
            print(f'  Skipping existing CSV: {output_file}', flush=True)
            continue
        rows = compute_pressure_data_for_cyclone(
            case_key, case_info, trop_cyclone_config.EXPERIMENTS,
        )
        with output_file.open('w', newline='') as destination:
            writer = csv.DictWriter(destination, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        print(f'Saved {output_file} ({len(rows)} rows)', flush=True)
        print(f'  Time: {time.time() - start:.1f}s\n', flush=True)


if __name__ == '__main__':
    sys.exit(main())
