#!/usr/bin/env python
"""Calculate RMSE comparison between experiments and control across lead times."""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import config, rmse_config
from utils import data_utils, query_data, rmse_utils


def compute_rmse_for_field(field_name, init):
    """Compute RMSE for one field across all experiments for one initialization."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    load_fn = field_config['load_fn']
    extract = field_config['extract']
    requires_time = field_config['requires_time_selection']
    
    exp_names = list(config.experiments.keys())
    lead_times = query_data.lead_times
    
    output_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_rmse_global_by_init'
    
    rows = []
    for i, lead in enumerate(lead_times, start=1):
        print(f'  {init} [{i}/{len(lead_times)}] T+{lead} h', flush=True)
        
        # Load control field
        ctrl_cube = load_fn(config.ctrl_id, init, f'{lead:03d}', cube_name)
        if requires_time:
            ctrl_field = extract(ctrl_cube, init, f'{lead:03d}')
        else:
            ctrl_field = extract(ctrl_cube)
        
        # Compute RMSE for each experiment
        for exp_name in exp_names:
            run_id = config.experiments[exp_name]
            try:
                exp_cube = load_fn(run_id, init, f'{lead:03d}', cube_name)
                if requires_time:
                    exp_field = extract(exp_cube, init, f'{lead:03d}')
                else:
                    exp_field = extract(exp_cube)
                
                rmse = rmse_utils.spatial_rmse(exp_field, ctrl_field)
                rows.append([exp_name, run_id, init, lead, rmse])
            except Exception as e:
                print(f'    Error loading {exp_name}: {e}', flush=True)
                continue
    
    # Save results
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f'{init}.csv'
    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['experiment', 'exp_id', 'initialization', 'lead_time_hours', 'rmse'])
        writer.writerows(rows)
    
    return rows


def main():
    parser = argparse.ArgumentParser(description='Calculate experiment-control RMSE for a field')
    parser.add_argument('field', help='Field name (e.g., air_pressure_at_sea_level, air_temperature)')
    parser.add_argument('--init', required=True, help='Initialization to process, e.g. 20251202T0000Z')
    args = parser.parse_args()
    
    # Validate field
    rmse_config.get_field_config(args.field)
    
    print(f'Processing {args.init}', flush=True)
    compute_rmse_for_field(args.field, args.init)


if __name__ == '__main__':
    main()
