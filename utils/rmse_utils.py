"""RMSE calculation utilities."""

import sys
from pathlib import Path

import numpy as np
import iris
import iris.analysis.cartography

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config
from utils import data_utils


ctrl_id = config.ctrl_id
data_dir = config.data_dir
sample_id = config.sample_id


def spatial_error_stats(cube_exp, cube_ctrl):
    """Return area-weighted RMS difference and spatial population standard deviation."""
    difference = cube_exp - cube_ctrl
    if difference.ndim != 2:
        raise ValueError(f'Expected a 2D difference field, got {difference.shape}')
    for name in ('latitude', 'longitude'):
        coord = difference.coord(name)
        if not coord.has_bounds():
            coord.guess_bounds()
    weights = iris.analysis.cartography.area_weights(difference, normalize=True)
    values = np.ma.masked_invalid(difference.data)
    if values.count() == 0:
        raise ValueError('No valid experiment-control values for spatial RMSE')
    mean = np.ma.average(values, weights=weights)
    rmse = np.sqrt(np.ma.average(values ** 2, weights=weights))
    std = np.sqrt(np.ma.average((values - mean) ** 2, weights=weights))
    return float(rmse), float(std)


def spatial_error_single(cube):
    """Return area-weighted RMS and spatial population standard deviation for a single field."""
    if cube.ndim != 2:
        raise ValueError(f'Expected a 2D field, got {cube.shape}')
    for name in ('latitude', 'longitude'):
        coord = cube.coord(name)
        if not coord.has_bounds():
            coord.guess_bounds()
    weights = iris.analysis.cartography.area_weights(cube, normalize=True)
    values = np.ma.masked_invalid(cube.data)
    if values.count() == 0:
        raise ValueError('No valid values for spatial RMS')
    mean = np.ma.average(values, weights=weights)
    rmse = np.sqrt(np.ma.average(values ** 2, weights=weights))
    std = np.sqrt(np.ma.average((values - mean) ** 2, weights=weights))
    return float(rmse), float(std)


def spatial_rmse(cube_exp, cube_ctrl):
    """Return area-weighted experiment-control RMS difference in the cubes' units."""
    return spatial_error_stats(cube_exp, cube_ctrl)[0]
