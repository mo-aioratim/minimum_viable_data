#!/usr/bin/env python
"""Plot normalized RMSE vs lead time, averaged across all fields.

Generates one plot showing mean normalized RMSE for each experiment at each lead time,
averaged across all fields and initializations in the date range. Each RMSE is
normalized by the control spatial std for the same field, initialization and lead time.

Example usage:
    python plot/plot_rmse_all_fields_by_lead.py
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
    """Load RMSE data for all fields and normalize by control std.
    
    Returns: {lead_time: {exp_name: [normalized_rmse_values]}}
    """
    rmse_data = {}  # lead_time -> exp_name -> [normalized_rmse_values]
    
    for field_name in rmse_config.FIELDS_TO_PLOT:
        cube_name = rmse_config.get_field_config(field_name)['cube_name']
        base_dir = config.plot_root / 'data' / config.sample_id
        
        # Load control std for normalization: (init, lead_time) -> std
        ctrl_std = {}
        for csv_file in sorted((base_dir / f'{cube_name}_control_std_by_init').glob('????????T*.csv')):
            init = csv_file.stem
            if not (start_date <= init[:8] <= end_date):
                continue
            
            try:
                with open(csv_file, 'r', newline='') as f:
                    for row in csv.DictReader(f):
                        ctrl_std[(init, int(row['lead_time_hours']))] = float(row['spatial_std'])
            except Exception as e:
                print(f'Warning: Error reading {csv_file}: {e}', flush=True)
        
        # Load RMSE and normalize
        for csv_file in sorted((base_dir / f'{cube_name}_rmse_global_by_init').glob('????????T*.csv')):
            init = csv_file.stem
            if not (start_date <= init[:8] <= end_date):
                continue
            
            try:
                with open(csv_file, 'r', newline='') as f:
                    for row in csv.DictReader(f):
                        lead_time = int(row['lead_time_hours'])
                        std = ctrl_std.get((init, lead_time))
                        if std is None or std == 0:
                            continue
                        exp_values = rmse_data.setdefault(lead_time, {}).setdefault(row['experiment'], [])
                        exp_values.append(float(row['rmse']) / std)
            except Exception as e:
                print(f'Warning: Error reading {csv_file}: {e}', flush=True)
    
    return rmse_data


def compute_mean_rmse_by_lead(rmse_data):
    """Compute mean normalized RMSE for each experiment at each lead time.
    
    Returns: {exp_name: {lead_time: mean_rmse}}
    """
    result = {}
    for lead_time, exp_data in rmse_data.items():
        for exp_name, values in exp_data.items():
            result.setdefault(exp_name, {})[lead_time] = np.mean(values)
    return result


def plot_by_lead(mean_rmse_by_lead, all_experiments, output_dir):
    """Plot normalized RMSE vs lead time with grouped bars."""
    lead_times = rmse_config.PLOT_LEAD_TIMES
    
    if not mean_rmse_by_lead:
        print('No data', flush=True)
        return
    
    colors = plot_utils.get_experiment_colors(all_experiments)
    labels = plot_utils.get_experiment_labels(all_experiments)
    
    fig, ax = plt.subplots(figsize=(10, 5), dpi=100, layout='constrained')
    
    x = np.arange(len(lead_times))
    n_exps = len(all_experiments)
    width = 0.8 / n_exps
    
    for i, exp_name in enumerate(all_experiments):
        values = [mean_rmse_by_lead.get(exp_name, {}).get(lead, np.nan) for lead in lead_times]
        offset = (i - (n_exps - 1) / 2) * width
        ax.bar(x + offset, values, width, label=labels[exp_name], color=colors[exp_name],
               edgecolor='black', linewidth=0.5)
    
    ax.set_xticks(x, labels=[str(lead) for lead in lead_times])
    ax.set_xlabel('Lead time (hours)', fontsize=10)
    ax.set_ylabel('Normalized RMSE (average)', fontsize=10)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    ax.legend(fontsize=9, loc='upper left', frameon=False)
    
    ax.set_title('Normalized RMSE by lead time (avg across fields)', fontsize=11, fontweight='semibold')
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / 'by_lead.png'
    fig.savefig(output_file, dpi=100)
    plt.close(fig)
    print(f'Saved {output_file}', flush=True)


def main():
    all_experiments = list(config.experiments.keys())
    start_date = rmse_config.PLOT_DATE_RANGE_START
    end_date = rmse_config.PLOT_DATE_RANGE_END
    
    print('Processing all fields combined...', flush=True)
    rmse_data = load_rmse_data_all_fields(start_date, end_date)
    mean_rmse_by_lead = compute_mean_rmse_by_lead(rmse_data)
    
    output_dir = config.plot_root / 'plots' / 'rmse' / 'all_fields_rmse_by_lead_normalized'
    plot_by_lead(mean_rmse_by_lead, all_experiments, output_dir)


if __name__ == '__main__':
    sys.exit(main())
