#!/usr/bin/env python
"""Plot overall mean normalized RMSE across all fields.

Generates one plot showing mean normalized RMSE for each experiment,
averaged across all fields, initializations, and lead times.

Example usage:
    python plot/plot_rmse_all_fields_overall.py
"""

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config, rmse_config
from utils import plot_utils


def load_rmse_data_all_fields(start_date, end_date):
    """Load all RMSE data for all fields and normalize.
    
    Returns: {exp_name: [normalized_rmse_values]}
    """
    rmse_data = {}  # exp_name -> [normalized_rmse_values]
    
    for field_name in rmse_config.FIELDS_TO_PLOT:
        field_config = rmse_config.get_field_config(field_name)
        cube_name = field_config['cube_name']
        
        # Load RMSE
        rmse_input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_rmse_global_by_init'
        rmse_by_field = {}  # exp_name -> [rmse_values]
        
        for csv_file in sorted(rmse_input_dir.glob('????????T*.csv')):
            init = csv_file.stem
            date = init[:8]
            
            if not (start_date <= date <= end_date):
                continue
            
            try:
                with open(csv_file, 'r', newline='') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        exp_name = row['experiment']
                        rmse = float(row['rmse'])
                        if exp_name not in rmse_by_field:
                            rmse_by_field[exp_name] = []
                        rmse_by_field[exp_name].append(rmse)
            except Exception as e:
                print(f'Warning: Error reading {csv_file}: {e}', flush=True)
        
        # Load control std for normalization
        ctrl_std_input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_control_std_by_init'
        ctrl_std_data = []
        
        for csv_file in sorted(ctrl_std_input_dir.glob('????????T*.csv')):
            init = csv_file.stem
            date = init[:8]
            
            if not (start_date <= date <= end_date):
                continue
            
            try:
                with open(csv_file, 'r', newline='') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        ctrl_std_data.append(float(row['spatial_std']))
            except Exception as e:
                print(f'Warning: Error reading {csv_file}: {e}', flush=True)
        
        # Normalize
        mean_std = np.mean(ctrl_std_data) if ctrl_std_data else 1.0
        if mean_std > 0:
            for exp_name in rmse_by_field:
                normalized = [rmse / mean_std for rmse in rmse_by_field[exp_name]]
                if exp_name not in rmse_data:
                    rmse_data[exp_name] = []
                rmse_data[exp_name].extend(normalized)
    
    return rmse_data


def compute_mean_rmse(rmse_data):
    """Compute mean RMSE for each experiment."""
    return {exp: np.mean(values) for exp, values in rmse_data.items()}


def plot_overall(mean_rmse, all_experiments, output_dir):
    """Plot mean normalized RMSE as bar chart."""
    if not mean_rmse:
        print('No data', flush=True)
        return
    
    fig, ax = plt.subplots(figsize=(8, 5), dpi=100, layout='constrained')
    plot_utils.plot_rmse_overall_bars(
        ax, mean_rmse, all_experiments, 'Normalized RMSE (average)',
        'Mean normalized RMSE (all fields)',
    )
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / 'overall.png'
    fig.savefig(output_file, dpi=100)
    plt.close(fig)
    print(f'Saved {output_file}', flush=True)


def main():
    all_experiments = list(config.experiments.keys())
    start_date = rmse_config.PLOT_DATE_RANGE_START
    end_date = rmse_config.PLOT_DATE_RANGE_END
    
    print('Processing all fields combined...', flush=True)
    rmse_data = load_rmse_data_all_fields(start_date, end_date)
    mean_rmse = compute_mean_rmse(rmse_data)
    
    output_dir = config.plot_root / 'plots' / 'rmse' / 'all_fields_rmse_overall_normalized'
    plot_overall(mean_rmse, all_experiments, output_dir)


if __name__ == '__main__':
    sys.exit(main())
