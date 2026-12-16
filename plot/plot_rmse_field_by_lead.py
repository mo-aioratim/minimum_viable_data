#!/usr/bin/env python
"""Plot RMSE vs lead time for each field, averaged across all dates.

Generates one plot per field showing how RMSE changes with lead time (24h, 48h, etc.),
with values averaged across all initializations in the date range.

Example usage:
    python plot/plot_rmse_field_by_lead.py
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


COLORS = ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00']


def get_experiment_colors(names):
    """Return consistent color map for experiment names."""
    return {name: COLORS[i % len(COLORS)] for i, name in enumerate(names)}


def load_rmse_data(field_name, start_date, end_date):
    """Load all RMSE data for a field in date range.
    
    Returns: {lead_time: {exp_name: [rmse_values]}}
    """
    cube_name = rmse_config.get_field_config(field_name)['cube_name']
    input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_rmse_global_by_init'
    
    rmse_data = {}  # lead_time -> exp_name -> [rmse_values]
    
    for csv_file in sorted(input_dir.glob('????????T*.csv')):
        init = csv_file.stem
        date = init[:8]
        
        if not (start_date <= date <= end_date):
            continue
        
        try:
            with open(csv_file, 'r', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    lead_time = int(row['lead_time_hours'])
                    exp_name = row['experiment']
                    rmse = float(row['rmse'])
                    
                    if lead_time not in rmse_data:
                        rmse_data[lead_time] = {}
                    if exp_name not in rmse_data[lead_time]:
                        rmse_data[lead_time][exp_name] = []
                    rmse_data[lead_time][exp_name].append(rmse)
        except Exception as e:
            print(f'Warning: Error reading {csv_file}: {e}', flush=True)
    
    return rmse_data


def compute_mean_rmse_by_lead(rmse_data):
    """Compute mean RMSE for each experiment at each lead time.
    
    Returns: {exp_name: {lead_time: mean_rmse}}
    """
    result = {}
    for lead_time, exp_data in rmse_data.items():
        for exp_name, values in exp_data.items():
            if exp_name not in result:
                result[exp_name] = {}
            result[exp_name][lead_time] = np.mean(values)
    return result


def plot_by_lead(field_name, mean_rmse_by_lead, all_experiments, rmse_label, output_dir):
    """Plot RMSE vs lead time with grouped bars."""
    lead_times = rmse_config.PLOT_LEAD_TIMES
    
    if not mean_rmse_by_lead or not any(mean_rmse_by_lead.values()):
        print(f'  No data for {field_name}', flush=True)
        return
    
    colors = get_experiment_colors(all_experiments)
    
    fig, ax = plt.subplots(figsize=(10, 5), dpi=100, layout='constrained')
    
    x = np.arange(len(lead_times))
    n_exps = len(all_experiments)
    width = 0.8 / n_exps
    
    for i, exp_name in enumerate(all_experiments):
        values = [mean_rmse_by_lead.get(exp_name, {}).get(lead, np.nan) for lead in lead_times]
        offset = (i - (n_exps - 1) / 2) * width
        ax.bar(x + offset, values, width, label=exp_name, color=colors[exp_name], 
               edgecolor='black', linewidth=0.5)
    
    ax.set_xticks(x, labels=[str(lead) for lead in lead_times])
    ax.set_xlabel('Lead time (hours)', fontsize=10)
    ax.set_ylabel(rmse_label, fontsize=10)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    ax.legend(fontsize=9, loc='upper left', frameon=False)
    
    ax.set_title(rmse_label, fontsize=11, fontweight='semibold')
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / 'by_lead.png'
    fig.savefig(output_file, dpi=100)
    plt.close(fig)
    print(f'  Saved {output_file}', flush=True)


def main():
    all_experiments = list(config.experiments.keys())
    start_date = rmse_config.PLOT_DATE_RANGE_START
    end_date = rmse_config.PLOT_DATE_RANGE_END
    
    for field_name in rmse_config.FIELDS_TO_PLOT:
        print(f'Processing {field_name}...', flush=True)
        field_config = rmse_config.get_field_config(field_name)
        rmse_label = field_config['rmse_label']
        
        rmse_data = load_rmse_data(field_name, start_date, end_date)
        mean_rmse_by_lead = compute_mean_rmse_by_lead(rmse_data)
        
        output_dir = config.plot_root / 'plots' / config.sample_id / f'{field_name.replace("_", "")}_rmse_by_lead'
        plot_by_lead(field_name, mean_rmse_by_lead, all_experiments, rmse_label, output_dir)


if __name__ == '__main__':
    sys.exit(main())
