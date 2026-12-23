"""Suggest cyclone case entries from an IBTrACS CSV without changing configuration."""

# From the repository root:
# python get_data/query_tropical_cyclones.py get_data/tropical_cyclone/ibtracs_last3years.csv 20251208 20260228
# python get_data/query_tropical_cyclones.py get_data/tropical_cyclone/ibtracs_last3years.csv 20251208 20260228 --selection first_day
# Add --selection first_day to select each cyclone's earliest 12Z USA_PRES record.

import argparse
import csv
from datetime import datetime, time
import math
from pathlib import Path
from pprint import pprint
import re
import warnings


def query_ibtracs_cases(filename, start_date, end_date, selection='min_pressure'):
    """Return CASES-style entries for storms with records in an inclusive date range.

    Dates use YYYYMMDD. By default, select the earliest minimum USA_PRES record
    within the range. With selection='first_day', select the earliest 12Z record
    with usable USA_PRES across the CSV, including the storm only if that date is
    within the range. Both modes require usable USA_PRES at the selected exact
    12Z valid time; unavailable cases are skipped with a warning. Extents cover
    the complete CSV track plus five degrees; IBTrACS LAT/LON are used as given.
    Intensities are IBTrACS reference values, not forecast intensities.
    First-day case keys end in '_start' to keep their outputs separate.
    """
    if selection not in ('min_pressure', 'first_day'):
        raise ValueError(f'Unknown selection: {selection}; use min_pressure or first_day')
    start = datetime.strptime(start_date, '%Y%m%d').date()
    end = datetime.strptime(end_date, '%Y%m%d').date()
    if start > end:
        raise ValueError('start_date must not be later than end_date')
    filename = Path(filename).resolve()
    project_dir = Path(__file__).resolve().parent.parent
    try:
        track_file = str(filename.relative_to(project_dir))
    except ValueError:
        track_file = str(filename)

    storms = {}
    with filename.open(newline='', encoding='utf-8-sig') as source:
        reader = csv.DictReader(source)
        required = {'SID', 'NAME', 'ISO_TIME', 'LAT', 'LON', 'TRACK_TYPE', 'USA_PRES'}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f'Missing IBTrACS columns in {filename}: {sorted(missing)}')
        for row in reader:
            sid = row['SID'].strip()
            if not sid:  # IBTrACS includes a units row beneath the header.
                continue
            timestamp = datetime.strptime(row['ISO_TIME'].strip(), '%Y-%m-%d %H:%M:%S')
            storms.setdefault(sid, []).append((timestamp, row))

    cases = {}
    for sid, records in sorted(storms.items()):
        records.sort(key=lambda record: record[0])
        in_range = [record for record in records if start <= record[0].date() <= end]
        if not in_range:
            continue
        if selection == 'first_day':
            candidates = [record for record in records if record[0].time() == time(12)]
        else:
            candidates = in_range
        if not candidates:
            if selection == 'first_day':
                warnings.warn(f'Skipping {sid}: no exact 12Z IBTrACS records.')
            continue
        pressures = []
        for timestamp, row in candidates:
            value = row['USA_PRES'].strip()
            if not value or value == '-999':
                continue
            pressure = float(value)
            if not math.isfinite(pressure) or pressure <= 0:
                raise ValueError(f'Invalid USA_PRES for {sid} at {timestamp}: {value}')
            pressures.append((pressure, timestamp))
        if not pressures:
            context = 'at 12Z in the CSV' if selection == 'first_day' else 'in the date range'
            warnings.warn(f'Skipping {sid}: no usable USA_PRES {context}.')
            continue
        if selection == 'first_day':
            selected_date = pressures[0][1].date()
            if not start <= selected_date <= end:
                continue
        else:
            selected_date = min(pressures, key=lambda item: item[0])[1].date()
        valid_time = datetime.combine(selected_date, time(12))
        if not any(timestamp == valid_time for timestamp, _ in records):
            warnings.warn(f'Skipping {sid}: no exact IBTrACS position at {valid_time} UTC.')
            continue
        if not any(timestamp == valid_time for _, timestamp in pressures):
            warnings.warn(f'Skipping {sid}: no usable USA_PRES at {valid_time} UTC.')
            continue
        if len(records) < 2 or len({timestamp for timestamp, _ in records}) != len(records):
            raise ValueError(f'Expected at least two unique track timestamps for {sid}')
        latitudes = []
        longitudes = []
        for timestamp, row in records:
            latitude = float(row['LAT'].strip())
            longitude = float(row['LON'].strip())
            latitudes.append(latitude)
            longitudes.append(longitude)
        if max(longitudes) - min(longitudes) > 180:
            warnings.warn(
                f'{sid}: track crosses the dateline; review the broad suggested extent.'
            )
        names = [
            row['NAME'].strip() for _, row in records
            if row['NAME'].strip() not in ('', 'NOT_NAMED', 'UNNAMED')
        ]
        name = names[0].title() if names else sid
        key = re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')
        suffix = '_start' if selection == 'first_day' else ''
        if f'{key}{suffix}' in cases:
            key = f'{key}_{sid.lower()}'
        key += suffix
        cases[key] = {
            'name': f'Tropical Cyclone {name}',
            'valid_time': valid_time.strftime('%Y%m%dT%H%MZ'),
            'extent': (
                min(longitudes) - 5, max(longitudes) + 5,
                min(latitudes) - 5, max(latitudes) + 5,
            ),
            'track': {'file': track_file, 'sid': sid},
        }
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('filename', type=Path, help='IBTrACS CSV to query')
    parser.add_argument('start_date', help='Inclusive start date, YYYYMMDD')
    parser.add_argument('end_date', help='Inclusive end date, YYYYMMDD')
    parser.add_argument(
        '--selection', choices=['min_pressure', 'first_day'], default='min_pressure',
        help=(
            'Select 12Z on the day of minimum USA_PRES within the range (default), '
            'or the earliest 12Z record with usable USA_PRES if its date is within the range'
        ),
    )
    args = parser.parse_args()
    pprint(
        query_ibtracs_cases(args.filename, args.start_date, args.end_date, args.selection),
        sort_dicts=False,
    )


if __name__ == '__main__':
    main()
