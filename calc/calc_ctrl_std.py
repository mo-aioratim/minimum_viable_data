#!/usr/bin/env python
"""Calculate control forecast spatial statistics for RMSE normalization."""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import config, rmse_config
from utils import rmse_utils


def compute_ctrl_std_for_init(field_name, init, lead_time):
    """Compute control spatial mean and std for one initialization."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    load_fn = field_config['load_fn']
    extract = field_config['extract']
    requires_time = field_config['requires_time_selection']
    
    output_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_control_std_by_init_lead{lead_time:03d}'
    output_dir.mkdir(parents=True, exist_ok=True)
    
    date = init[:8]
    print(f'Computing control std for {init} at T+{lead_time}h', flush=True)
    
    try:
        ctrl_cube = load_fn(config.ctrl_id, init, f'{lead_time:03d}', cube_name)
        
        if requires_time:
            ctrl_field = extract(ctrl_cube, init, f'{lead_time:03d}')
        else:
            ctrl_field = extract(ctrl_cube)
        
        # Compute spatial mean and std
        mean, std = rmse_utils.spatial_error_single(ctrl_field)
        
        # Save results
        output_file = output_dir / f'{init}.csv'
        with open(output_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['initialization', 'date', 'lead_time_hours', 'spatial_mean', 'spatial_std'])
            writer.writerow([init, date, lead_time, mean, std])
        
        print(f'Saved {output_file}', flush=True)
        return output_file
        
    except Exception as e:
        print(f'Error loading {init}: {e}', flush=True)
        raise


def main():
    parser = argparse.ArgumentParser(description='Calculate control spatial statistics for one initialization')
    parser.add_argument('field', help='Field name')
    parser.add_argument('--init', required=True, help='Initialization (e.g., 20251201T1200Z)')
    parser.add_argument('--lead-time', type=int, default=24, help='Lead time in hours (default: 24)')
    args = parser.parse_args()
    
    rmse_config.get_field_config(args.field)
    compute_ctrl_std_for_init(args.field, args.init, args.lead_time)


if __name__ == '__main__':
    main()
