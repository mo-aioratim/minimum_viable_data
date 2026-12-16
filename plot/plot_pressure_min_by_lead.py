#!/usr/bin/env python
"""Plot minimum pressure difference (forecast - observed) vs lead time for tropical cyclones.

One plot per cyclone case. Each plot shows pressure difference by lead time, with different
colors for each experiment. Error bars show distance (km) from actual cyclone location to 
predicted minimum location.

Example usage:
    python plot/plot_pressure_min_by_lead.py
"""

import csv
import sys
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config, trop_cyclone_config
from utils import data_utils
import iris


COLORS = ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00']


# def get_experiment_colors(names):
#     """Return consistent color map for experiment names."""
#     return {name: COLORS[i % len(COLORS)] for i, name in enumerate(names)}

def get_experiment_colors(names):
    """Return consistent color map for experiment names."""
    color_map = {name: 'black' if name == 'Control' else COLORS[i % len(COLORS)] 
                 for i, name in enumerate(names)}
    return color_map


def distance_km(lat1, lon1, lat2, lon2):
    """Haversine distance between two points in km."""
    from math import radians, cos, sin, asin, sqrt
    
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    r = 6371  # Radius of earth in kilometers
    return c * r


def get_observed_data_at_valid_time(ibtracs_file, storm_id, valid_time):
    """Get USA_PRES, USA_LAT, USA_LON from IBTrACS at the exact valid time.
    
    Returns:
        (pressure_hpa, lat, lon) or (None, None, None) if not found
    """
    target_iso = valid_time.strftime('%Y-%m-%d %H:%M:%S')
    
    with Path(ibtracs_file).open('r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['SID'].strip() == storm_id and row['ISO_TIME'].strip() == target_iso:
                usa_pres_str = row['USA_PRES'].strip()
                if usa_pres_str and usa_pres_str != '-999':
                    lat = float(row['USA_LAT'].strip())
                    lon = float(row['USA_LON'].strip())
                    pres = float(usa_pres_str)
                    return pres, lat, lon
    
    return None, None, None


def find_minimum_in_region(pressure_cube, extent):
    """Find minimum pressure value and its location within a region defined by extent.
    
    Args:
        pressure_cube: Iris cube with pressure data
        extent: (west, east, south, north) in degrees, or None for global
    
    Returns:
        (min_pressure, min_latitude, min_longitude)
    """
    if extent is None:
        sub_cube = pressure_cube
    else:
        west, east, south, north = extent
        sub_cube = pressure_cube.intersection(
            latitude=(south, north),
            longitude=(west, east)
        )
    
    min_idx = np.unravel_index(np.nanargmin(sub_cube.data), sub_cube.data.shape)
    min_lat = float(sub_cube.coord('latitude').points[min_idx[0]])
    min_lon = float(sub_cube.coord('longitude').points[min_idx[1]])
    min_pres = float(sub_cube.extract(iris.Constraint(latitude=min_lat, longitude=min_lon)).data.item())
    
    # Debug output - check coordinate points at edge
    # print(f'      Cube shape: {sub_cube.shape}, Lat range: {sub_cube.coord("latitude").points.min():.1f}-{sub_cube.coord("latitude").points.max():.1f}, Lon range: {sub_cube.coord("longitude").points.min():.1f}-{sub_cube.coord("longitude").points.max():.1f}', flush=True)
    # print(f'      Data stats: min={np.nanmin(sub_cube.data):.1f}, max={np.nanmax(sub_cube.data):.1f}, mean={np.nanmean(sub_cube.data):.1f}', flush=True)
    # print(f'      First few lon points: {sub_cube.coord("longitude").points[:5]}', flush=True)
    # print(f'      First few lat points: {sub_cube.coord("latitude").points[:5]}', flush=True)
    # print(f'      Data slice at lon index 0: min={np.nanmin(sub_cube.data[:, 0]):.1f}, at lon index 1: min={np.nanmin(sub_cube.data[:, 1]):.1f}', flush=True)
    # print(f'      Min found at index {min_idx}: pressure={min_pres:.1f} hPa, lat={min_lat:.2f}, lon={min_lon:.2f}', flush=True)
    
    return min_pres, min_lat, min_lon


def load_pressure_data_for_cyclone(case_key, case_info, all_experiments):
    """Load pressure data for all lead times and experiments for a cyclone.
    
    Returns:
        {exp_name: {lead_time_hours: {pressure_min, min_lat, min_lon, distance_km}}}
        or None if observed pressure is unavailable
    """
    print(f'  Parsing valid time...', flush=True)
    valid_time = data_utils.parse_forecast_valid_time(case_info['valid_time'])
    
    # Get observed data
    track_info = case_info.get('track', {})
    ibtracs_file = config.project_dir / track_info['file']
    storm_id = track_info['sid']
    
    print(f'  Loading observed data from IBTrACS...', flush=True)
    observed_pres, obs_lat, obs_lon = get_observed_data_at_valid_time(ibtracs_file, storm_id, valid_time)
    
    if observed_pres is None:
        print(f'  No observed data available at valid time for {case_key}', flush=True)
        return None
    print(f'  Observed: pressure={observed_pres} hPa, lat={obs_lat:.2f}, lon={obs_lon:.2f}', flush=True)
    
    extent = case_info.get('extent')
    if extent:
        print(f'  Region extent (W, E, S, N): {extent}', flush=True)
    
    print(f'  Finding all forecasts for valid time...', flush=True)
    forecasts = data_utils.find_all_forecasts_for_time(valid_time)
    print(f'  Found {len(forecasts)} forecast lead times', flush=True)
    
    result = {}
    
    for exp_name, exp_id in all_experiments.items():
        print(f'  Loading {exp_name} ({exp_id})...', flush=True)
        result[exp_name] = {}
        
        for i, (date_id, time_id) in enumerate(forecasts):
            lead_hours = int(time_id)
            print(f'    [{i+1}/{len(forecasts)}] Lead time {lead_hours}h...', flush=True)
            
            try:
                pressure = data_utils.load_forecast_field(
                    exp_id, date_id, time_id, 'air_pressure_at_sea_level', units='hPa'
                )
                
                min_pres, min_lat, min_lon = find_minimum_in_region(pressure, extent)
                # print(f'      Observed: lat={obs_lat:.2f}, lon={obs_lon:.2f}', flush=True)
                # print(f'      Forecast min: lat={min_lat:.2f}, lon={min_lon:.2f}', flush=True)
                dist_km = distance_km(obs_lat, obs_lon, min_lat, min_lon)
                # print(f'      Distance: {dist_km:.1f} km', flush=True)
                
                result[exp_name][lead_hours] = {
                    'pressure_min': float(min_pres),
                    'min_lat': float(min_lat),
                    'min_lon': float(min_lon),
                    'distance_km': dist_km,
                }
            except Exception as e:
                # Missing data - will be NaN
                result[exp_name][lead_hours] = {
                    'pressure_min': np.nan,
                    'min_lat': np.nan,
                    'min_lon': np.nan,
                    'distance_km': np.nan,
                }
                print(f'      Warning: {e}', flush=True)
    
    return result, observed_pres


def plot_pressure_min_by_lead(case_key, case_info, pressure_data, observed_pres, 
                               all_experiments, output_dir):
    """Plot pressure minimum difference vs lead time (top) and distance (bottom)."""
    if pressure_data is None:
        return
    
    print(f'  Generating plot...', flush=True)
    colors = get_experiment_colors(list(all_experiments.keys()))
    lead_times = sorted([lead for exp_data in pressure_data.values() for lead in exp_data.keys()])
    
    if not lead_times:
        print(f'  No data to plot for {case_key}', flush=True)
        return
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 8), dpi=100, layout='constrained')
    
    for exp_name in all_experiments.keys():
        leads = []
        diffs = []
        distances = []
        
        for lead in lead_times:
            if lead in pressure_data[exp_name]:
                data = pressure_data[exp_name][lead]
                if not np.isnan(data['pressure_min']):
                    leads.append(lead)
                    diff = data['pressure_min'] - observed_pres
                    diffs.append(diff)
                    distances.append(data['distance_km'])
        
        if leads:
            ax1.plot(leads, diffs, marker='o', label=exp_name, color=colors[exp_name], 
                    alpha=0.7, markersize=7, linewidth=1.5)
            ax2.plot(leads, distances, marker='o', color=colors[exp_name], 
                    alpha=0.7, markersize=7, linewidth=1.5)
    
    ax1.axhline(y=0, color='black', linestyle='--', linewidth=1, alpha=0.5)
    ax1.set_ylabel('Pressure difference: forecast - observed (hPa)', fontsize=11)
    ax1.set_ylim(-50, 50)
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=10, loc='best', frameon=False)
    
    case_name = case_info['name']
    ax1.set_title(f'{case_name}\nObserved min pressure: {observed_pres} hPa', 
                 fontsize=11, fontweight='semibold')
    
    ax2.set_xlabel('Lead time (hours)', fontsize=11)
    ax2.set_ylabel('Distance from actual cyclone center (km)', fontsize=11)
    ax2.set_ylim(0, 1500)
    ax2.grid(True, alpha=0.3)
    
    ax1.set_xticks(lead_times)
    ax1.set_xticklabels([])
    ax2.set_xticks(lead_times)
    ax2.set_xticklabels([str(t) for t in lead_times])
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f'{case_key}_pressure_min.png'
    print(f'  Saving figure to {output_file}...', flush=True)
    fig.savefig(output_file, dpi=100)
    plt.close(fig)
    print(f'  Saved {output_file}', flush=True)


def main():
    import time
    
    all_experiments = trop_cyclone_config.EXPERIMENTS
    output_base = config.project_dir / 'outputs' / 'plots' / 'pressure_min_by_lead'
    
    cyclones = list(trop_cyclone_config.CASES.items())
    
    for case_idx, (case_key, case_info) in enumerate(cyclones, 1):
        start = time.time()
        print(f'[{case_idx}/{len(cyclones)}] Processing {case_key}...', flush=True)
        
        result = load_pressure_data_for_cyclone(case_key, case_info, all_experiments)
        
        if result is None:
            print(f'  Skipping {case_key} - no observed data', flush=True)
            print(f'  Time: {time.time() - start:.1f}s\n', flush=True)
            continue
        
        pressure_data, observed_pres = result
        
        output_dir = output_base / case_key
        plot_pressure_min_by_lead(case_key, case_info, pressure_data, observed_pres, 
                                  all_experiments, output_dir)
        
        elapsed = time.time() - start
        print(f'  Time: {elapsed:.1f}s\n', flush=True)


if __name__ == '__main__':
    sys.exit(main())
