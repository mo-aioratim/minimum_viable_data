import warnings
import sys
from pathlib import Path
from datetime import datetime, timedelta

import numpy as np
import iris
import iris.util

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


def load_air_temperature_1p5m(run_id, date_id, time_id):
    """Load air temperature at 1.5m (m01s03i236) from forecast file."""
    filename = forecast_file(run_id, date_id, time_id)
    cubes = iris.load(str(filename), 'air_temperature')
    for c in cubes:
        if c.attributes.get('STASH', '') == 'm01s03i236':
            return c
    raise ValueError(f"Could not find air_temperature with STASH=m01s03i236 in {filename}")


def load_x_wind_10m(run_id, date_id, time_id):
    """Load x wind at 10m (m01s03i225) from forecast file."""
    filename = forecast_file(run_id, date_id, time_id)
    cubes = iris.load(str(filename), 'x_wind')
    for c in cubes:
        if c.attributes.get('STASH', '') == 'm01s03i225':
            return c
    raise ValueError(f"Could not find x_wind with STASH=m01s03i225 in {filename}")


def load_y_wind_10m(run_id, date_id, time_id):
    """Load y wind at 10m (m01s03i226) from forecast file."""
    filename = forecast_file(run_id, date_id, time_id)
    cubes = iris.load(str(filename), 'y_wind')
    for c in cubes:
        if c.attributes.get('STASH', '') == 'm01s03i226':
            return c
    raise ValueError(f"Could not find y_wind with STASH=m01s03i226 in {filename}")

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
