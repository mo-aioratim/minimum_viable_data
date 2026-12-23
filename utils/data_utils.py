import warnings
import sys
from pathlib import Path
from datetime import datetime, timedelta

import numpy as np
import iris
import iris.util
import iris.analysis
import iris.coord_systems

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config
from iris.warnings import IrisDefaultingWarning, IrisLoadWarning

# Suppress noisy Iris warnings printed on every file load
warnings.filterwarnings('ignore', category=IrisLoadWarning)
# project() assumes WGS84 because the file has no coord system; fine for plotting
warnings.filterwarnings('ignore', category=IrisDefaultingWarning)
warnings.filterwarnings('ignore', message='You are using legacy date precision', category=FutureWarning)

ctrl_id = config.ctrl_id
data_dir = config.data_dir
sample_id = config.sample_id

def forecast_file(run_id, date_id, time_id):
    filename = f'{date_id}_glm_t{time_id}.ff'
    return data_dir / run_id / sample_id / date_id / filename


def load_cube(run_id, date_id, time_id, cube_name):
    filename = forecast_file(run_id, date_id, time_id)
    if not filename.exists():
        raise FileNotFoundError(f'Forecast file not found: {filename}')
    return iris.load_cube(str(filename), cube_name)

def prepare_atmos_cube(cube, units=None):
    """Select a single 2D atmospheric field and optionally convert its units."""
    cube = iris.util.squeeze(cube.copy())
    if cube.ndim != 2:
        raise ValueError(f'Expected a single 2D atmospheric field, got {cube.shape}')
    if units is not None:
        cube.convert_units(units)
    return cube


def _load_cube_with_stash(run_id, date_id, time_id, cube_name, stash):
    filename = forecast_file(run_id, date_id, time_id)
    for cube in iris.load(str(filename), cube_name):
        if cube.attributes.get('STASH', '') == stash:
            return cube
    raise ValueError(f'Could not find {cube_name} with STASH={stash} in {filename}')


def load_air_temperature_1p5m(run_id, date_id, time_id):
    """Load air temperature at 1.5m (m01s03i236) from forecast file."""
    return _load_cube_with_stash(run_id, date_id, time_id, 'air_temperature', 'm01s03i236')


def load_x_wind_10m(run_id, date_id, time_id):
    """Load x wind at 10m (m01s03i225) from forecast file."""
    return _load_cube_with_stash(run_id, date_id, time_id, 'x_wind', 'm01s03i225')


def load_y_wind_10m(run_id, date_id, time_id):
    """Load y wind at 10m (m01s03i226) from forecast file."""
    return _load_cube_with_stash(run_id, date_id, time_id, 'y_wind', 'm01s03i226')


def extract_10m_wind_speed(x_wind_cube, y_wind_cube):
    x = prepare_atmos_cube(x_wind_cube)
    y = prepare_atmos_cube(y_wind_cube)
    speed = (x ** 2 + y ** 2) ** 0.5  # Iris cube maths
    speed.rename('wind_speed')
    return speed


def load_10m_wind_speed(run_id, date_id, time_id):
    """Load 10m wind speed from x and y components."""
    x_wind = load_x_wind_10m(run_id, date_id, time_id)
    y_wind = load_y_wind_10m(run_id, date_id, time_id)
    return extract_10m_wind_speed(x_wind, y_wind)


def extract_air_temperature_at_lead_time(cube, date_id, time_id):
    """Extract air temperature at 1.5m for the correct lead time.
    
    Air temperature cubes have 6 time points. This selects the one matching
    initialization + lead_time_hours.
    """
    lead_hours = int(time_id)
    init_dt = datetime.strptime(date_id, '%Y%m%dT%H%MZ')
    target_dt = init_dt + timedelta(hours=lead_hours)
    
    time_coord = cube.coord('time')
    dates = time_coord.units.num2date(time_coord.points)
    
    # Convert cftime objects to Python datetime for comparison
    times_as_datetime = [datetime(*d.timetuple()[:6]) for d in dates]
    times_as_timestamps = np.array([t.timestamp() for t in times_as_datetime])
    target_timestamp = target_dt.timestamp()
    closest_idx = np.argmin(np.abs(times_as_timestamps - target_timestamp))
    
    cube_at_time = cube[closest_idx]
    return prepare_atmos_cube(cube_at_time, units='K')

def available_ids(path, pattern, index):
    return {p.name.split('.')[index] for p in path.glob(pattern)}

def available_times(path, date_id):
    return {p.stem.rsplit('_glm_t', 1)[1]
            for p in path.glob(f'{date_id}_glm_t*.ff')}


def parse_forecast_valid_time(value):
    """Parse a UTC valid time on the 00/06/12/18Z forecast schedule."""
    from datetime import timezone

    try:
        if len(value) == 14 and value.endswith('Z'):
            target = datetime.strptime(value, '%Y%m%dT%H%MZ')
        elif len(value) == 12 and value.endswith('Z'):
            target = datetime.strptime(value, '%Y%m%dT%HZ')
        else:
            target = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError as error:
        raise ValueError(
            'Use a UTC valid time such as 20260101T0000Z or 2026-01-01T00:00Z'
        ) from error
    if target.tzinfo is None:
        target = target.replace(tzinfo=timezone.utc)
    target = target.astimezone(timezone.utc)
    if target.hour % 6 or target.minute or target.second or target.microsecond:
        raise ValueError('Valid time must fall exactly on 00Z, 06Z, 12Z or 18Z')
    return target


def find_all_forecasts_for_time(target_datetime):
    """Return all 7S (initialization, padded lead) pairs, shortest lead first."""
    target = parse_forecast_valid_time(target_datetime.isoformat())
    return [
        ((target - timedelta(hours=lead)).strftime('%Y%m%dT%H%MZ'), f'{lead:03d}')
        for lead in range(24, 169, 24)
    ]


def forecast_file_for_sample(run_id, date_id, time_id, sample='atmos_sample_02'):
    """Build a forecast path without changing the existing sample default."""
    filename = f'{date_id}_glm_t{int(time_id):03d}.ff'
    return data_dir / run_id / sample / date_id / filename


def find_forecast_file(run_id, date_id, time_id):
    """Find a nonempty forecast file in atmos_sample_01 only."""
    filename = forecast_file_for_sample(run_id, date_id, time_id, 'atmos_sample_01')
    if filename.is_file() and filename.stat().st_size:
        return filename
    return None


def load_forecast_field(run_id, date_id, time_id, cube_name, stash=None, units=None):
    """Load a single 2D field from the selected atmos_sample_02 forecast file."""
    filename = find_forecast_file(run_id, date_id, time_id)
    if filename is None:
        raise FileNotFoundError(
            f'Missing forecast: {run_id} {date_id} T+{int(time_id)}; '
            'retrieve it with get_data/get_forecast_at_time.py first'
        )
    cubes = iris.load(str(filename), cube_name)
    if stash is not None:
        cubes = [cube for cube in cubes if str(cube.attributes.get('STASH', '')) == stash]
    if len(cubes) != 1:
        raise ValueError(
            f'Expected one {cube_name} cube (STASH={stash}) in {filename}, found {len(cubes)}'
        )
    return prepare_atmos_cube(cubes[0], units=units)


def prepare_wind_components(x_wind_cube, y_wind_cube):
    """Put geographic 10m winds on a shared latitude/longitude grid in m/s."""

    components = []
    for cube in (x_wind_cube, y_wind_cube):
        cube = prepare_atmos_cube(cube, units='m s-1')
        latitude = cube.coord('latitude')
        longitude = cube.coord('longitude')
        if latitude.ndim != 1 or longitude.ndim != 1:
            raise ValueError('Wind plotting requires one-dimensional latitude and longitude')
        for coord in (latitude, longitude):
            if coord.coord_system is not None and not isinstance(
                coord.coord_system, iris.coord_systems.GeogCS,
            ):
                raise ValueError('Wind plotting requires unrotated geographic components')
            coord.convert_units('degrees')
        lat_dims = cube.coord_dims(latitude)
        lon_dims = cube.coord_dims(longitude)
        if len(lat_dims) != 1 or len(lon_dims) != 1 or lat_dims == lon_dims:
            raise ValueError('Latitude and longitude must span separate wind-grid dimensions')
        order = [lat_dims[0], lon_dims[0]]
        if order != [0, 1]:
            cube.transpose(order)
        components.append(cube)
    x_wind, y_wind = components
    if (
        x_wind.coord('latitude') != y_wind.coord('latitude')
        or x_wind.coord('longitude') != y_wind.coord('longitude')
    ):
        y_wind = y_wind.regrid(x_wind, iris.analysis.Linear(extrapolation_mode='mask'))
    return x_wind, y_wind


def load_forecast_wind(run_id, date_id, time_id):
    """Load 10m winds from the selected file, aligning staggered grids if needed."""
    x_wind = load_forecast_field(
        run_id, date_id, time_id, 'x_wind', stash='m01s03i225', units='m s-1',
    )
    y_wind = load_forecast_field(
        run_id, date_id, time_id, 'y_wind', stash='m01s03i226', units='m s-1',
    )
    return prepare_wind_components(x_wind, y_wind)


def load_ibtracs_track(filename, storm_id, valid_time):
    """Load main IBTrACS LAT/LON positions and an exact UTC valid-time marker."""
    import csv
    from datetime import timezone

    points = []
    track_types = set()
    usa_pres_by_time = {}
    usa_pres_at_valid = None
    with Path(filename).open(newline='', encoding='utf-8-sig') as source:
        reader = csv.DictReader(source)
        required = {'SID', 'ISO_TIME', 'LAT', 'LON', 'TRACK_TYPE'}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f'Missing IBTrACS columns in {filename}: {sorted(missing)}')
        for row in reader:
            if row['SID'].strip() != storm_id:
                continue
            time = datetime.strptime(row['ISO_TIME'].strip(), '%Y-%m-%d %H:%M:%S')
            latitude = float(row['LAT'].strip())
            longitude = float(row['LON'].strip())
            time = time.replace(tzinfo=timezone.utc)
            points.append((time, latitude, longitude))
            track_types.add(row['TRACK_TYPE'].strip())
            usa_pres_by_time[time] = row.get('USA_PRES', '')
    if len(points) < 2:
        raise ValueError(f'Expected at least two IBTrACS positions for {storm_id} in {filename}')
    points.sort()
    if len({point[0] for point in points}) != len(points):
        raise ValueError(f'Duplicate IBTrACS timestamps for {storm_id} in {filename}')
    target = (
        valid_time.replace(tzinfo=timezone.utc) if valid_time.tzinfo is None
        else valid_time.astimezone(timezone.utc)
    )
    position = next((point for point in points if point[0] == target), None)
    if position is None:
        raise ValueError(
            f'No exact IBTrACS position for {storm_id} at {target.isoformat()}; '
            f'track spans {points[0][0].isoformat()} to {points[-1][0].isoformat()}. '
            'No interpolation is applied.'
        )
    usa_pres_str = usa_pres_by_time[position[0]].strip()
    if usa_pres_str and usa_pres_str != '-999':
        usa_pres_at_valid = float(usa_pres_str)
    provisional = any('PROVISIONAL' in status.upper() for status in track_types)
    return {
        'latitudes': [point[1] for point in points],
        'longitudes': [point[2] for point in points],
        'position': (position[1], position[2]),
        'usa_pres': usa_pres_at_valid,
        'label': 'IBTrACS provisional track' if provisional else 'IBTrACS track',
    }

# Simpler version

# def load_ibtracs_track(filename, storm_id, valid_time):
#     """Load an IBTrACS track and the position/pressure at an exact UTC valid time."""
#     with Path(filename).open(newline='', encoding='utf-8-sig') as source:
#         rows = [row for row in csv.DictReader(source) if row['SID'].strip() == storm_id]

#     # IBTrACS ISO_TIME is naive UTC, so compare against a naive UTC target.
#     target = valid_time
#     if target.tzinfo is not None:
#         target = target.astimezone(timezone.utc).replace(tzinfo=None)

#     times = [datetime.strptime(row['ISO_TIME'].strip(), '%Y-%m-%d %H:%M:%S') for row in rows]
#     if target not in times:
#         raise ValueError(f'No exact IBTrACS position for {storm_id} at {target} in {filename}')
#     match = rows[times.index(target)]

#     pressure = match['USA_PRES'].strip()
#     provisional = any('PROVISIONAL' in row['TRACK_TYPE'].upper() for row in rows)
#     return {
#         'latitudes': [float(row['LAT']) for row in rows],
#         'longitudes': [float(row['LON']) for row in rows],
#         'position': (float(match['LAT']), float(match['LON'])),
#         'usa_pres': float(pressure) if pressure not in ('', '-999') else None,
#         'label': 'IBTrACS provisional track' if provisional else 'IBTrACS track',
#     }