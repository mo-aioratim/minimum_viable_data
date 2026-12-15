#!/usr/bin/env python
"""Calculate control forecast spatial statistics for RMSE normalization."""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import config, rmse_config
from utils import data_utils, query_data, rmse_utils


def compute_ctrl_std_for_init(field_name, init):
    """Compute control spatial mean and std for one initialization across all lead times."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    load_fn = field_config['load_fn']
    extract = field_config['extract']
    requires_time = field_config['requires_time_selection']
    
    lead_times = query_data.lead_times
    
    output_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_control_std_by_init'
    output_dir.mkdir(parents=True, exist_ok=True)
    
    date = init[:8]
    output_file = output_dir / f'{init}.csv'
    
    # Read existing lead times from CSV if it exists
    existing_leads = set()
    file_exists = output_file.exists()
    if file_exists:
        try:
            with open(output_file, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    existing_leads.add(int(row['lead_time_hours']))
        except (FileNotFoundError, ValueError, KeyError):
            pass
    
    # Filter to only new lead times
    new_leads = [lt for lt in lead_times if lt not in existing_leads]
    
    if not new_leads:
        print(f'All lead times already computed for {init}', flush=True)
        return output_file
    
    # Compute new lead times
    rows = []
    for lead_time in new_leads:
        print(f'Computing control std for {init} at T+{lead_time}h', flush=True)
        
        try:
            ctrl_cube = load_fn(config.ctrl_id, init, f'{lead_time:03d}', cube_name)
            
            if requires_time:
                ctrl_field = extract(ctrl_cube, init, f'{lead_time:03d}')
            else:
                ctrl_field = extract(ctrl_cube)
            
            # Compute spatial mean and std
            mean, std = rmse_utils.spatial_error_single(ctrl_field)
            rows.append([init, date, lead_time, mean, std])
            
        except Exception as e:
            print(f'Error loading {init} at T+{lead_time}h: {e}', flush=True)
            raise
    
    # Write results (append if file exists, create if not)
    mode = 'a' if file_exists else 'w'
    with open(output_file, mode, newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['initialization', 'date', 'lead_time_hours', 'spatial_mean', 'spatial_std'])
        writer.writerows(rows)
    
    print(f'Saved {output_file} ({len(rows)} new rows)', flush=True)
    return output_file


def main():
    parser = argparse.ArgumentParser(description='Calculate control spatial statistics for one initialization')
    parser.add_argument('field', help='Field name')
    parser.add_argument('--init', required=True, help='Initialization (e.g., 20251201T1200Z)')
    args = parser.parse_args()
    
    rmse_config.get_field_config(args.field)
    compute_ctrl_std_for_init(args.field, args.init)


if __name__ == '__main__':
    main()

