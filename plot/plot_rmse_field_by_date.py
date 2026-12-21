#!/usr/bin/env python
"""Plot RMSE by initialization date for each field and lead time.

Generates one plot per field per lead time, showing how RMSE varies across
initialization dates. Each plot has bars grouped by date, one bar per experiment.

Example usage:
    python plot/plot_rmse_field_by_date.py --measure raw
    python plot/plot_rmse_field_by_date.py --measure normalized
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
from utils import plot_utils


def load_rmse_data(field_name, lead_time, start_date, end_date):
    """Load RMSE data for all experiments across initializations in date range.
    
    Returns: {date: {exp_name: rmse_value}}
    """
    cube_name = rmse_config.get_field_config(field_name)['cube_name']
    input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_rmse_global_by_init'
    
    rmse_by_date = {}  # date -> {exp_name -> rmse}
    
    # Scan all CSV files matching date range
    for csv_file in sorted(input_dir.glob('????????T*.csv')):
        init = csv_file.stem
        date = init[:8]
        
        # Filter by date range
        if not (start_date <= date <= end_date):
            continue
        
        try:
            with open(csv_file, 'r', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if int(row['lead_time_hours']) == lead_time:
                        exp_name = row['experiment']
                        rmse = float(row['rmse'])
                        if date not in rmse_by_date:
                            rmse_by_date[date] = {}
                        rmse_by_date[date][exp_name] = rmse
        except Exception as e:
            print(f'Warning: Error reading {csv_file}: {e}', flush=True)
    
    return rmse_by_date


def load_control_std(field_name, lead_time, start_date, end_date):
    """Load control spatial std for normalization.
    
    Returns: {date: std_value}
    """
    cube_name = rmse_config.get_field_config(field_name)['cube_name']
    input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_control_std_by_init'
    
    ctrl_std_by_date = {}
    
    # Scan all CSV files matching date range
    for csv_file in sorted(input_dir.glob('????????T*.csv')):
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
    
    return ctrl_std_by_date


def normalize_rmse(rmse_by_date, ctrl_std_by_date):
    """Normalize RMSE by control std deviation."""
    normalized = {}
    for date, exp_data in rmse_by_date.items():
        std = ctrl_std_by_date.get(date)
        if std is None or std == 0:
            continue
        normalized[date] = {exp: rmse / std for exp, rmse in exp_data.items()}
    return normalized


def plot_rmse_by_date(field_name, lead_time, rmse_data, all_experiments, measure, rmse_label, output_dir):
    """Plot RMSE or normalized RMSE by date with overlapping bars (widths inversely proportional to values)."""
    if not rmse_data:
        print(f'  No data for {field_name} T+{lead_time}h', flush=True)
        return
    
    all_dates = sorted(rmse_data.keys())
    
    fig, ax = plt.subplots(figsize=(14, 5), dpi=100, layout='constrained')
    plot_utils.plot_rmse_by_date_bars(ax, all_dates, rmse_data, all_experiments)
    
    x = np.arange(len(all_dates))
    ax.set_xticks(x[::3], labels=all_dates[::3], rotation=45, ha='right', fontsize=9)
    ax.set_xlabel('Initialization date', fontsize=10)
    ax.set_ylabel(rmse_label, fontsize=10)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    ax.legend(fontsize=9, loc='upper left', frameon=False)
    
    cube_name = rmse_config.get_field_config(field_name)['cube_name']
    ax.set_title(f'{rmse_label} | T+{lead_time}h', fontsize=11, fontweight='semibold')
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f't{lead_time:03d}.png'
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
    lead_times = rmse_config.PLOT_LEAD_TIMES
    
    for field_name in rmse_config.FIELDS_TO_PLOT:
        print(f'Processing {field_name}...', flush=True)
        field_config = rmse_config.get_field_config(field_name)
        rmse_label = field_config['rmse_label']
        
        # For normalized, remove units from label
        if args.measure == 'normalized':
            rmse_label = rmse_label.replace(' RMSE', '').replace(' (hPa)', '').replace(' (K)', '').replace(' (mm/day)', '').replace(' (m/s)', '')
            rmse_label = f'{rmse_label} normalized RMSE'
        
        output_dir = config.plot_root / 'plots' / 'rmse' / f'{field_name}_rmse_by_date_{args.measure}'
        
        for lead_time in lead_times:
            print(f'  Lead time T+{lead_time}h...', flush=True)
            
            rmse_by_date = load_rmse_data(field_name, lead_time, start_date, end_date)
            
            if args.measure == 'normalized':
                ctrl_std_by_date = load_control_std(field_name, lead_time, start_date, end_date)
                rmse_by_date = normalize_rmse(rmse_by_date, ctrl_std_by_date)
            
            plot_rmse_by_date(field_name, lead_time, rmse_by_date, all_experiments, 
                            args.measure, rmse_label, output_dir)


if __name__ == '__main__':
    sys.exit(main())
