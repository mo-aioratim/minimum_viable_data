#!/usr/bin/env python
"""Plot overall mean RMSE for each field across all lead times and dates.

Generates one plot per field showing mean RMSE for each experiment,
averaged across all initializations in the date range and all lead times.

Example usage:
    python plot/plot_rmse_field_overall.py --measure raw
    python plot/plot_rmse_field_overall.py --measure normalized
"""

import argparse
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config, rmse_config


COLORS = ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00']


def get_experiment_colors(names):
    """Return consistent color map for experiment names."""
    return {name: COLORS[i % len(COLORS)] for i, name in enumerate(names)}


def load_rmse_data(field_name, start_date, end_date):
    """Load all RMSE data for a field in date range.
    
    Returns: {exp_name: [rmse_values]}
    """
    cube_name = rmse_config.get_field_config(field_name)['cube_name']
    input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_rmse_global_by_init'
    
    rmse_data = {}  # exp_name -> [rmse_values]
    
    for csv_file in sorted(input_dir.glob('????????T*.csv')):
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
                    if exp_name not in rmse_data:
                        rmse_data[exp_name] = []
                    rmse_data[exp_name].append(rmse)
        except Exception as e:
            print(f'Warning: Error reading {csv_file}: {e}', flush=True)
    
    return rmse_data


def load_control_std(field_name, start_date, end_date):
    """Load all control std data for a field in date range.
    
    Returns: [std_values]
    """
    cube_name = rmse_config.get_field_config(field_name)['cube_name']
    input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_control_std_by_init'
    
    ctrl_std_data = []
    
    for csv_file in sorted(input_dir.glob('????????T*.csv')):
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
    
    return ctrl_std_data


def normalize_rmse(rmse_data, ctrl_std_data):
    """Normalize RMSE by mean control std deviation."""
    if not ctrl_std_data:
        return rmse_data
    
    mean_std = np.mean(ctrl_std_data)
    if mean_std == 0:
        return rmse_data
    
    return {exp: [rmse / mean_std for rmse in values] for exp, values in rmse_data.items()}


def compute_mean_rmse(rmse_data):
    """Compute mean RMSE for each experiment."""
    return {exp: np.mean(values) for exp, values in rmse_data.items()}


def plot_overall(field_name, mean_rmse, all_experiments, measure, rmse_label, output_dir):
    """Plot mean RMSE as bar chart."""
    if not mean_rmse:
        print(f'  No data for {field_name}', flush=True)
        return
    
    # Sort by value (descending for raw, ascending for normalized)
    sorted_exps = sorted(mean_rmse.items(), key=lambda x: x[1], reverse=(measure == 'raw'))
    exp_names = [exp for exp, _ in sorted_exps]
    values = [val for _, val in sorted_exps]
    
    colors = get_experiment_colors(all_experiments)
    bar_colors = [colors[exp] for exp in exp_names]
    
    fig, ax = plt.subplots(figsize=(8, 5), dpi=100, layout='constrained')
    
    x = np.arange(len(exp_names))
    ax.bar(x, values, 0.6, color=bar_colors, edgecolor='black', linewidth=0.5)
    
    ax.set_xticks(x, labels=exp_names, rotation=45, ha='right', fontsize=10)
    ax.set_ylabel(rmse_label, fontsize=10)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    
    ax.set_title(rmse_label, fontsize=11, fontweight='semibold')
    
    # Add value labels on bars
    for i, (exp, val) in enumerate(zip(exp_names, values)):
        ax.text(i, val, f'{val:.3f}', ha='center', va='bottom', fontsize=9)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / 'overall.png'
    fig.savefig(output_file, dpi=100)
    plt.close(fig)
    print(f'  Saved {output_file}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measure', choices=['raw', 'normalized'], default='raw',
                        help='RMSE measure: raw (with units) or normalized by control std')
    args = parser.parse_args()
    
    all_experiments = list(config.experiments.keys())
    start_date = rmse_config.PLOT_DATE_RANGE_START
    end_date = rmse_config.PLOT_DATE_RANGE_END
    
    for field_name in rmse_config.FIELDS_TO_PLOT:
        print(f'Processing {field_name}...', flush=True)
        field_config = rmse_config.get_field_config(field_name)
        rmse_label = field_config['rmse_label']
        
        rmse_data = load_rmse_data(field_name, start_date, end_date)
        
        if args.measure == 'normalized':
            ctrl_std_data = load_control_std(field_name, start_date, end_date)
            rmse_data = normalize_rmse(rmse_data, ctrl_std_data)
            rmse_label = rmse_label.replace(' RMSE', '').replace(' (hPa)', '').replace(' (K)', '').replace(' (mm/day)', '').replace(' (m/s)', '')
            rmse_label = f'{rmse_label} normalized RMSE'
        
        mean_rmse = compute_mean_rmse(rmse_data)
        
        output_dir = config.plot_root / 'plots' / config.sample_id / f'{field_name.replace("_", "")}_rmse_overall_{args.measure}'
        plot_overall(field_name, mean_rmse, all_experiments, args.measure, rmse_label, output_dir)


if __name__ == '__main__':
    sys.exit(main())
