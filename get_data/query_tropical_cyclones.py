"""Suggest cyclone case entries from an IBTrACS CSV without changing configuration."""

# From the repository root:
# python get_data/query_tropical_cyclones.py get_data/tropical_cyclone/ibtracs_last3years.csv 20251208 20260228
# python get_data/query_tropical_cyclones.py get_data/tropical_cyclone/ibtracs_last3years.csv 20251208 20260228 --selection first_day
# Add --selection first_day to select 12Z on each cyclone's first recorded day.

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
    within the range. With selection='first_day', select the actual first recorded
    date, including only storms that began within the range, without requiring
    usable pressure. Both modes require an exact 12Z position on the selected
    date; unavailable cases are skipped with a warning. Extents cover the complete
    CSV track plus five degrees; IBTrACS LAT/LON are used as given.
    Intensities are IBTrACS reference values, not forecast intensities.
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
        required = {'SID', 'NAME', 'ISO_TIME', 'LAT', 'LON', 'TRACK_TYPE'}
        if selection == 'min_pressure':
            required.add('USA_PRES')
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
        if selection == 'first_day':
            selected_date = records[0][0].date()
            if not start <= selected_date <= end:
                continue
        else:
            in_range = [record for record in records if start <= record[0].date() <= end]
            if not in_range:
                continue
            pressures = []
            for timestamp, row in in_range:
                value = row['USA_PRES'].strip()
                if not value or value == '-999':
                    continue
                pressure = float(value)
                if not math.isfinite(pressure) or pressure <= 0:
                    raise ValueError(f'Invalid USA_PRES for {sid} at {timestamp}: {value}')
                pressures.append((pressure, timestamp))
            if not pressures:
                warnings.warn(f'Skipping {sid}: no usable USA_PRES in the date range.')
                continue
            selected_date = min(pressures, key=lambda item: item[0])[1].date()
        valid_time = datetime.combine(selected_date, time(12))
        if not any(timestamp == valid_time for timestamp, _ in records):
            warnings.warn(f'Skipping {sid}: no exact IBTrACS position at {valid_time} UTC.')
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
        if key in cases:
            key = f'{key}_{sid.lower()}'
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
            'or the first recorded day for storms beginning within the range'
        ),
    )
    args = parser.parse_args()
    pprint(
        query_ibtracs_cases(args.filename, args.start_date, args.end_date, args.selection),
        sort_dicts=False,
    )


if __name__ == '__main__':
    main()
