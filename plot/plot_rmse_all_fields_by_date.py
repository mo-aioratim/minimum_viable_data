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
    
    output_dir = config.plot_root / 'plots' / config.sample_id / 'all_fields_rmse_by_date_normalized'
    
    print('Processing all fields combined...', flush=True)
    for lead_time in lead_times:
        print(f'  Lead time T+{lead_time}h...', flush=True)
        rmse_data = load_rmse_data_all_fields(lead_time, start_date, end_date)
        plot_rmse_by_date(lead_time, rmse_data, all_experiments, output_dir)


if __name__ == '__main__':
    sys.exit(main())
