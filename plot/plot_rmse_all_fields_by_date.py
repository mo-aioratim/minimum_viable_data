#!/usr/bin/env python
"""Plot normalized RMSE by initialization date, averaged across all fields.

Generates one plot per lead time showing how normalized RMSE varies across
initialization dates, with values averaged over all fields.

Example usage:
    python plot/plot_rmse_all_fields_by_date.py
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


def load_rmse_data_all_fields(lead_time, start_date, end_date):
    """Load RMSE data for all fields and normalize by control std.
    
    Returns: {date: {exp_name: [normalized_rmse_values]}}
    """
    rmse_by_date = {}  # date -> {exp_name -> [values]}
    
    for field_name in rmse_config.FIELDS_TO_PLOT:
        field_config = rmse_config.get_field_config(field_name)
        cube_name = field_config['cube_name']
        
        # Load RMSE
        rmse_input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_rmse_global_by_init'
        rmse_by_date_field = {}
        
        for csv_file in sorted(rmse_input_dir.glob('????????T*.csv')):
            init = csv_file.stem
            date = init[:8]
            
            if not (start_date <= date <= end_date):
                continue
            
            try:
                with open(csv_file, 'r', newline='') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if int(row['lead_time_hours']) == lead_time:
                            exp_name = row['experiment']
                            rmse = float(row['rmse'])
                            if date not in rmse_by_date_field:
                                rmse_by_date_field[date] = {}
                            rmse_by_date_field[date][exp_name] = rmse
            except Exception as e:
                print(f'Warning: Error reading {csv_file}: {e}', flush=True)
        
        # Load control std for normalization
        ctrl_std_input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_control_std_by_init'
        ctrl_std_by_date = {}
        
        for csv_file in sorted(ctrl_std_input_dir.glob('????????T*.csv')):
            init = csv_file.stem
            date = init[:8]
            
            if not (start_date <= date <= end_date):
                continue
            
            try:
                with open(csv_file, 'r', newline='') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if int(row['lead_time_hours']) == lead_time:
                            ctrl_std_by_date[date] = float(row['spatial_std'])
            except Exception as e:
                print(f'Warning: Error reading {csv_file}: {e}', flush=True)
        
        # Normalize
        for date in rmse_by_date_field:
            std = ctrl_std_by_date.get(date)
            if std is None or std == 0:
                continue
            if date not in rmse_by_date:
                rmse_by_date[date] = {}
            for exp_name, rmse in rmse_by_date_field[date].items():
                if exp_name not in rmse_by_date[date]:
                    rmse_by_date[date][exp_name] = []
                rmse_by_date[date][exp_name].append(rmse / std)
    
    # Average across fields
    rmse_by_date_avg = {}
    for date, exp_data in rmse_by_date.items():
        rmse_by_date_avg[date] = {exp: np.mean(values) for exp, values in exp_data.items()}
    
    return rmse_by_date_avg


def plot_rmse_by_date(lead_time, rmse_data, all_experiments, output_dir):
    """Plot normalized RMSE by date with overlapping bars (widths inversely proportional to values)."""
    if not rmse_data:
        print(f'  No data for lead time T+{lead_time}h', flush=True)
        return
    
    all_dates = sorted(rmse_data.keys())
    
    fig, ax = plt.subplots(figsize=(14, 5), dpi=100, layout='constrained')
    plot_utils.plot_rmse_by_date_bars(ax, all_dates, rmse_data, all_experiments)
    
    x = np.arange(len(all_dates))
    ax.set_xticks(x[::3], labels=all_dates[::3], rotation=45, ha='right', fontsize=9)
    ax.set_xlabel('Initialization date', fontsize=10)
    ax.set_ylabel('Normalized RMSE (average)', fontsize=10)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    ax.legend(fontsize=9, loc='upper left', frameon=False)
    
    ax.set_title(f'Normalized RMSE (avg across fields) | T+{lead_time}h', fontsize=11, fontweight='semibold')
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f't{lead_time:03d}.png'
    fig.savefig(output_file, dpi=100)
    plt.close(fig)
    print(f'  Saved {output_file}', flush=True)


def main():
    all_experiments = list(config.experiments.keys())
    start_date = rmse_config.PLOT_DATE_RANGE_START
    end_date = rmse_config.PLOT_DATE_RANGE_END
    lead_times = rmse_config.PLOT_LEAD_TIMES
    
    output_dir = config.plot_root / 'plots' / 'rmse' / 'all_fields_rmse_by_date_normalized'
    
    print('Processing all fields combined...', flush=True)
    for lead_time in lead_times:
        print(f'  Lead time T+{lead_time}h...', flush=True)
        rmse_data = load_rmse_data_all_fields(lead_time, start_date, end_date)
        plot_rmse_by_date(lead_time, rmse_data, all_experiments, output_dir)


if __name__ == '__main__':
    sys.exit(main())
