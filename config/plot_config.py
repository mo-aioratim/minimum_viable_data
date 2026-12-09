"""Configuration for plot colorbars, levels, and labels for each variable."""

import numpy as np

# Colorbar styling configuration
dpi = 150
cbar_fontsize = 11
discrete_cbar = False

VARIABLES = {
    'air_pressure_at_sea_level': {
        'cube_name': 'air_pressure_at_sea_level',
        'levels': np.arange(950, 1051, 10),
        'cmap': 'viridis',
        'label': 'Sea-level pressure (hPa)',
        'diff_levels': np.arange(-10, 11, 2),
        'diff_cmap': 'RdBu_r',
        'diff_label': 'Sea-level pressure difference (hPa)',
    },
    'air_temperature': {
        'cube_name': 'air_temperature',
        'levels': np.arange(250, 311, 5),
        'cmap': 'RdYlBu_r',
        'label': 'Air temperature at 1.5m (K)',
        'diff_levels': np.arange(-6, 7, 1),
        'diff_cmap': 'RdBu_r',
        'diff_label': 'Air temperature difference (K)',
    },
    'convective_rainfall_flux': {
        'cube_name': 'convective_rainfall_flux',
        'levels': np.arange(0, 51, 5),
        'cmap': 'Blues',
        'label': 'Convective rainfall flux (mm/day)',
        'diff_levels': np.arange(-15, 16, 2.5),
        'diff_cmap': 'BrBG',
        'diff_label': 'Convective rainfall flux difference (mm/day)',
    },
    '10m_wind_speed': {
        'cube_name': '10m_wind_speed',
        'levels': np.arange(0, 31, 5),
        'cmap': 'viridis',
        'label': '10m wind speed (m/s)',
        'diff_levels': np.arange(-10, 11, 2),
        'diff_cmap': 'RdBu_r',
        'diff_label': '10m wind speed difference (m/s)',
    },
}


def get_var_config(var_name):
    """Get colorbar configuration for a variable."""
    if var_name not in VARIABLES:
        raise ValueError(f"Unknown variable: {var_name}. Available: {list(VARIABLES.keys())}")
    return VARIABLES[var_name]


def get_wind_field_config():
    """Reuse wind-speed styling with settings for the new overlay plots."""
    return {
        **get_var_config('10m_wind_speed'),
        'streamline_density': 1.0,
        'vector_rows': 20,
        'vector_scale': 400,
        'vector_key_speed': 20,
    }
