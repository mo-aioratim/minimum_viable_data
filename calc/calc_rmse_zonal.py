#!/usr/bin/env python
"""Calculate zonal RMSE profiles with latitude alignment."""

import argparse
import csv
import sys
from pathlib import Path
import iris.analysis as ia

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import config, rmse_config
from utils import data_utils, query_data, rmse_utils


def compute_zonal_rmse_for_field(field_name, init):
    """Compute zonal RMSE for one field across all experiments for one initialization."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    load_fn = field_config['load_fn']
    extract = field_config['extract']
    requires_time = field_config['requires_time_selection']
    
    exp_names = list(config.experiments.keys())
    lead_times = query_data.lead_times
    
    output_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_zonal_rmse_by_init'
    
    rows_by_lead = {lead: {} for lead in lead_times}
    
    for i, lead in enumerate(lead_times, start=1):
        print(f'  {init} [{i}/{len(lead_times)}] T+{lead} h', flush=True)
        
        # Load control field
        ctrl_cube = load_fn(config.ctrl_id, init, f'{lead:03d}', cube_name)
        if requires_time:
            ctrl_field = extract(ctrl_cube, init, f'{lead:03d}')
        else:
            ctrl_field = extract(ctrl_cube)
        
        # Get latitude points
        lats = ctrl_field.coord('latitude').points
        
        # Compute zonal RMSE for each experiment
        for exp_name in exp_names:
            run_id = config.experiments[exp_name]
            try:
                exp_cube = load_fn(run_id, init, f'{lead:03d}', cube_name)
                if requires_time:
                    exp_field = extract(exp_cube, init, f'{lead:03d}')
                else:
                    exp_field = extract(exp_cube)
                
                # Compute RMSE per latitude (averaged over longitude)
                # diff = exp_field.data - ctrl_field.data
                # lat_rmse = np.sqrt(np.nanmean(diff ** 2, axis=1))
                # lat_spread = np.nanstd(diff, axis=1)

                diff = exp_field - ctrl_field
                lat_rmse_cube = diff.collapsed('longitude', ia.RMS)
                lat_spread_cube = diff.collapsed('longitude', ia.STD_DEV)

                lat_rmse = lat_rmse_cube.data
                lat_spread = lat_spread_cube.data

                rows_by_lead[lead][exp_name] = (lat_rmse, lat_spread)
            except Exception as e:
                print(f'    Error loading {exp_name}: {e}', flush=True)
                continue
    
    # Save results (one CSV per initialization)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f'{init}.csv'
    
    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        # Header: initialization, lead_time_hours, latitude, exp1_rmse, exp2_rmse, ..., exp1_spread, exp2_spread, ...
        header = ['initialization', 'lead_time_hours', 'latitude'] + \
                 [f'{name}_rmse' for name in exp_names] + [f'{name}_spread' for name in exp_names]
        writer.writerow(header)
        
        for lead, exp_data in sorted(rows_by_lead.items()):
            if not exp_data:
                continue
            # Get latitudes from control field (all experiments have same latitudes and shape)
            # lats = ctrl_field.coord('latitude').points
            lats = diff.coord('latitude').points
            
            for lat_idx, lat in enumerate(lats):
                row = [init, lead, lat]
                for exp_name in exp_names:
                    if exp_name in exp_data:
                        lat_rmse, lat_spread = exp_data[exp_name]
                        row.append(lat_rmse[lat_idx])
                    else:
                        row.append(np.nan)
                for exp_name in exp_names:
                    if exp_name in exp_data:
                        lat_rmse, lat_spread = exp_data[exp_name]
                        row.append(lat_spread[lat_idx])
                    else:
                        row.append(np.nan)
                writer.writerow(row)
    
    return output_file


def main():
    parser = argparse.ArgumentParser(description='Calculate zonal RMSE for a field')
    parser.add_argument('field', help='Field name')
    parser.add_argument('--init', required=True, help='Initialization to process, e.g. 20251202T0000Z')
    args = parser.parse_args()
    
    # Validate field
    rmse_config.get_field_config(args.field)
    
    print(f'Processing {args.init}', flush=True)
    compute_zonal_rmse_for_field(args.field, args.init)


if __name__ == '__main__':
    main()
