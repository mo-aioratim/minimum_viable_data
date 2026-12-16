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

COLORS = ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00']

def calculate_bar_widths(values, max_width=0.6, min_width=0.25):
    """Calculate bar widths inversely proportional to absolute value.
    Smallest absolute value gets max_width, largest gets min_width."""
    abs_vals = np.array([abs(v) if not np.isnan(v) else 0 for v in values])
    max_abs = np.max(abs_vals) if np.max(abs_vals) > 0 else 1.0
    min_abs = np.min(abs_vals[abs_vals > 0]) if np.any(abs_vals > 0) else max_abs
    
    # Invert: smallest value gets max_width, largest gets min_width
    widths = []
    for v in abs_vals:
        if v == 0 or np.isnan(v):
            w = max_width
        else:
            # Interpolate from max_width down to min_width based on value
            frac = (v - min_abs) / (max_abs - min_abs) if max_abs > min_abs else 0
            w = max_width - frac * (max_width - min_width)
        widths.append(w)
    return np.array(widths)


def get_experiment_colors(names):
    """Return consistent color map for experiment names."""
    return {name: COLORS[i % len(COLORS)] for i, name in enumerate(names)}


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
    colors = get_experiment_colors(all_experiments)
    
    fig, ax = plt.subplots(figsize=(14, 5), dpi=100, layout='constrained')
    
    x = np.arange(len(all_dates))
    labels_added = set()
    
    for date_idx, date in enumerate(all_dates):
        # Get values for this date, sorted by absolute value (largest first)
        date_exps = [(name, rmse_data[date].get(name, np.nan)) for name in all_experiments]
        date_exps.sort(key=lambda x: abs(x[1]) if not np.isnan(x[1]) else 0, reverse=True)
        
        values = [v for _, v in date_exps]
        widths = calculate_bar_widths(values)
        
        # Plot with increasing zorder so larger bars appear behind
        for zorder, ((name, value), width) in enumerate(zip(date_exps, widths)):
            if np.isnan(value):
                continue
            label = name if name not in labels_added else ""
            ax.bar([date_idx], [value], width, label=label, 
                   color=colors[name], edgecolor='black', linewidth=0.5, zorder=zorder)
            if name not in labels_added:
                labels_added.add(name)
    
    ax.set_xticks(x, labels=all_dates, rotation=45, ha='right', fontsize=9)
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
        
        output_dir = config.plot_root / 'plots' / config.sample_id / f'{field_name.replace("_", "")}_rmse_by_date_{args.measure}'
        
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
