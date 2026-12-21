"""
Field configuration for RMSE comparisons.

Each field config specifies:
- cube_name: name to pass to load_cube
- load_fn: function to load the cube (handles STASH filtering if needed)
- extract: function to convert loaded cube to 2D field
- rmse_label: description for plot titles
- rmse_levels: levels for RMSE plot
- requires_time_selection: whether extract() needs date_id and time_id
"""

import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from utils import data_utils as utils

# Extraction functions

def extract_pressure(cube):
    """Sea-level pressure in hPa."""
    return utils.prepare_atmos_cube(cube, units='hPa')


def extract_air_temperature(cube, date_id, time_id):
    """Air temperature at 1.5m (m01s03i236) for the correct lead time."""
    return utils.extract_air_temperature_at_lead_time(cube, date_id, time_id)


def extract_convective_rainfall_flux(cube):
    """Convective rainfall flux in mm/day."""
    seconds_per_day = 86400
    return utils.prepare_atmos_cube(cube) * seconds_per_day


def extract_10m_wind_speed(cube):
    """10m wind speed in m/s (already calculated by load_10m_wind_speed)."""
    return utils.prepare_atmos_cube(cube)


# Field configurations

FIELDS = {
    'air_pressure_at_sea_level': {
        'cube_name': 'air_pressure_at_sea_level',
        'load_fn': lambda run_id, init, lead, cube_name: utils.load_cube(run_id, init, lead, cube_name),
        'extract': extract_pressure,
        'rmse_label': 'Sea-level pressure RMSE (hPa)',
        'rmse_levels': np.arange(0, 11, 2),
        'requires_time_selection': False,
    },
    'air_temperature': {
        'cube_name': 'air_temperature',
        'load_fn': lambda run_id, init, lead, cube_name: utils.load_air_temperature_1p5m(run_id, init, lead),
        'extract': extract_air_temperature,
        'rmse_label': 'Air temperature 1.5m RMSE (K)',
        'rmse_levels': np.arange(0, 2.1, 0.5),
        'requires_time_selection': True,
    },
    'convective_rainfall_flux': {
        'cube_name': 'convective_rainfall_flux',
        'load_fn': lambda run_id, init, lead, cube_name: utils.load_cube(run_id, init, lead, cube_name),
        'extract': extract_convective_rainfall_flux,
        'rmse_label': 'Convective rainfall flux RMSE (mm/day)',
        'rmse_levels': np.arange(0, 1.1, 0.25),
        'requires_time_selection': False,
    },
    '10m_wind_speed': {
        'cube_name': '10m_wind_speed',
        'load_fn': lambda run_id, init, lead, cube_name: utils.load_10m_wind_speed(run_id, init, lead),
        'extract': extract_10m_wind_speed,
        'rmse_label': '10m wind speed RMSE (m/s)',
        'rmse_levels': np.arange(0, 1.6, 0.25),
        'requires_time_selection': False,
    },
}


def get_field_config(field_name):
    """Get configuration for a field, with validation."""
    if field_name not in FIELDS:
        raise ValueError(f"Unknown field: {field_name}. Available: {list(FIELDS.keys())}")
    return FIELDS[field_name]


# Plotting configuration

FIELDS_TO_PLOT = list(FIELDS.keys())

# Cycles and lead times for plotting
PLOT_CYCLES = ['0000Z', '1200Z']
PLOT_LEAD_TIMES = [24, 48, 72, 96, 120, 144, 168]

# Date ranges for plotting (YYYYMMDD format)
PLOT_DATE_RANGE_START = '20251202'  
PLOT_DATE_RANGE_END = '20260228'  

# Experiments with data for only part of the date range. Their overall and by-lead
# plot labels show the last date with complete RMSE data within the plot date range.
PARTIAL_EXPERIMENTS = ['Sondes']