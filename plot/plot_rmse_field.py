#!/usr/bin/env python
"""Generate comprehensive RMSE plots for a single field: overall, per-date, per-lead-time.

Produces plots with options for normalized or raw RMSE.
Normalized RMSE divides by control standard deviation or mean.
"""

import sys
from pathlib import Path
import csv
import argparse

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config, plot_config, rmse_config, font_config
from utils import plot_utils, query_data


def aggregate_across_inits_and_leads(data_by_date_and_lead):
    """Aggregate RMSE values: average across all inits and lead times.
    
    Args:
        data_by_date_and_lead: {exp_name: {date: {lead_time: [values]}}}
    
    Returns:
        {exp_name: single_value}
    """
    exp_names = list(data_by_date_and_lead.keys())
    overall = {}
    
    for exp_name in exp_names:
        all_values = []
        for date_data in data_by_date_and_lead[exp_name].values():
            for lead_values in date_data.values():
                all_values.extend(lead_values)
        
        if all_values:
            overall[exp_name] = np.mean(all_values)
        else:
            overall[exp_name] = np.nan
    
    return overall


def aggregate_across_inits(data_by_date_and_lead):
    """Aggregate RMSE values: average across all inits for each (date, lead).
    
    Args:
        data_by_date_and_lead: {exp_name: {date: {lead_time: [values]}}}
    
    Returns:
        {exp_name: {date: {lead_time: single_value}}}
    """
    exp_names = list(data_by_date_and_lead.keys())
    aggregated = {name: {} for name in exp_names}
    
    for exp_name in exp_names:
        for date, lead_data in data_by_date_and_lead[exp_name].items():
            if date not in aggregated[exp_name]:
                aggregated[exp_name][date] = {}
            for lead, values in lead_data.items():
                aggregated[exp_name][date][lead] = np.mean(values) if values else np.nan
    
    return aggregated


def aggregate_by_date(aggregated_by_date_and_lead):
    """Average across lead times for each date.
    
    Args:
        aggregated_by_date_and_lead: {exp_name: {date: {lead_time: value}}}
    
    Returns:
        {exp_name: {date: single_value}}
    """
    exp_names = list(aggregated_by_date_and_lead.keys())
    by_date = {name: {} for name in exp_names}
    
    for exp_name in exp_names:
        for date, lead_data in aggregated_by_date_and_lead[exp_name].items():
            values = list(lead_data.values())
            by_date[exp_name][date] = np.mean(values) if values else np.nan
    
    return by_date


def aggregate_by_lead(aggregated_by_date_and_lead):
    """Average across dates for each lead time.
    
    Args:
        aggregated_by_date_and_lead: {exp_name: {date: {lead_time: value}}}
    
    Returns:
        {exp_name: {lead_time: single_value}}
    """
    exp_names = list(aggregated_by_date_and_lead.keys())
    by_lead = {name: {} for name in exp_names}
    
    for exp_name in exp_names:
        for date_data in aggregated_by_date_and_lead[exp_name].values():
            for lead, value in date_data.items():
                if lead not in by_lead[exp_name]:
                    by_lead[exp_name][lead] = []
                by_lead[exp_name][lead].append(value)
        
        # Average across all dates
        for lead in by_lead[exp_name]:
            values = by_lead[exp_name][lead]
            by_lead[exp_name][lead] = np.mean(values) if values else np.nan
    
    return by_lead


def plot_overall(field_name, data, normalized=False, norm_type='std'):
    """Plot overall mean RMSE (averaged over all inits, dates, and lead times)."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    rmse_label = field_config['rmse_label']
    
    exp_names = list(config.experiments.keys())
    
    # Compute overall mean for each experiment
    overall = {}
    for exp_name in exp_names:
        all_values = []
        for date_data in data[exp_name].values():
            for lead_values in date_data.values():
                all_values.extend(lead_values)
        if all_values:
            overall[exp_name] = np.mean(all_values)
    
    if not overall:
        print(f'  No data for overall plot', flush=True)
        return
    
    # Sort by value
    sorted_exps = sorted(overall.items(), key=lambda x: x[1] if not np.isnan(x[1]) else float('inf'))
    exp_names_sorted = [name for name, _ in sorted_exps]
    values_sorted = [val for _, val in sorted_exps]
    
    fig, ax = plt.subplots(figsize=(8, 5), dpi=plot_config.dpi, layout='constrained')
    
    color_map = plot_utils.get_experiment_colors(exp_names)
    colors = [color_map[name] for name in exp_names_sorted]
    
    x = np.arange(len(exp_names_sorted))
    max_width = 0.6
    
    bars = ax.bar(x, values_sorted, max_width, color=colors, edgecolor='black', linewidth=0.5)
    
    ax.set_xticks(x, labels=exp_names_sorted, rotation=45, ha='right')
    
    if normalized:
        ylabel = f'Normalized RMSE (error / ctrl {norm_type})'
    else:
        ylabel = rmse_label
    font_config.apply_ylabel(ax, ylabel)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    font_config.apply_tick_labels(ax)
    
    rmse_short = rmse_label.replace(' RMSE', '')
    title_suffix = ' (normalized)' if normalized else ''
    font_config.apply_title(ax, f'{rmse_short} - Overall{title_suffix}')
    
    output_dir = config.plot_root / 'plots' / config.sample_id
    output_dir.mkdir(parents=True, exist_ok=True)
    suffix = f'_normalized_{norm_type}' if normalized else ''
    output_file = output_dir / f'{cube_name}_rmse_overall{suffix}.png'
    fig.savefig(output_file)
    plt.close(fig)
    print(f'Saved {output_file}', flush=True)


def plot_by_date(field_name, data, normalized=False, norm_type='std'):
    """Plot RMSE by date (averaged over lead times)."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    rmse_label = field_config['rmse_label']
    
    exp_names = list(config.experiments.keys())
    
    # Aggregate across inits first
    agg_by_date_lead = aggregate_across_inits(data)
    
    # Then average across lead times
    by_date = aggregate_by_lead(agg_by_date_lead)
    
    # Build data structure for plotting: {exp_name: {date: [values]}}
    measure_by_date = {name: {} for name in exp_names}
    all_dates = set()
    
    for exp_name in exp_names:
        for date, lead_data in agg_by_date_lead[exp_name].items():
            values = list(lead_data.values())
            measure_by_date[exp_name][date] = values
            all_dates.add(date)
    
    all_dates = sorted(all_dates)
    
    if not all_dates:
        print(f'  No data for by-date plot', flush=True)
        return
    
    output_dir = config.plot_root / 'plots' / config.sample_id
    fig, ax = plt.subplots(figsize=(12, 5), dpi=plot_config.dpi, layout='constrained')
    
    if normalized:
        measure_label = f'Normalized RMSE (error / ctrl {norm_type})'
    else:
        measure_label = rmse_label
    
    plot_utils.plot_by_date_bars(ax, all_dates, measure_by_date, exp_names, measure_label)
    
    rmse_short = rmse_label.replace(' RMSE', '')
    title_suffix = ' (normalized)' if normalized else ''
    font_config.apply_title(ax, f'{rmse_short} - By Date{title_suffix}')
    
    output_dir.mkdir(parents=True, exist_ok=True)
    suffix = f'_normalized_{norm_type}' if normalized else ''
    output_file = output_dir / f'{cube_name}_rmse_by_date{suffix}.png'
    fig.savefig(output_file)
    plt.close(fig)
    print(f'Saved {output_file}', flush=True)


def plot_by_lead_time(field_name, data, normalized=False, norm_type='std'):
    """Plot RMSE by lead time (averaged over dates and inits)."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    rmse_label = field_config['rmse_label']
    
    exp_names = list(config.experiments.keys())
    lead_times = query_data.lead_times
    
    # Aggregate across inits first
    agg_by_date_lead = aggregate_across_inits(data)
    
    # Then average across dates
    by_lead = aggregate_by_lead(agg_by_date_lead)
    
    # Build data structure for plotting: {exp_name: {lead_time: [values]}}
    measure_by_lead = {name: {} for name in exp_names}
    
    for exp_name in exp_names:
        for lead in lead_times:
            values = []
            for date_data in agg_by_date_lead[exp_name].values():
                if lead in date_data:
                    values.append(date_data[lead])
            if values:
                measure_by_lead[exp_name][lead] = values
    
    output_dir = config.plot_root / 'plots' / config.sample_id
    fig, ax = plt.subplots(figsize=(10, 4.5), dpi=plot_config.dpi, layout='constrained')
    
    if normalized:
        measure_label = f'Normalized RMSE (error / ctrl {norm_type})'
    else:
        measure_label = rmse_label
    
    plot_utils.plot_by_lead_time_bars(ax, lead_times, measure_by_lead, exp_names, measure_label)
    
    rmse_short = rmse_label.replace(' RMSE', '')
    title_suffix = ' (normalized)' if normalized else ''
    font_config.apply_title(ax, f'{rmse_short} - By Lead Time{title_suffix}')
    
    output_dir.mkdir(parents=True, exist_ok=True)
    suffix = f'_normalized_{norm_type}' if normalized else ''
    output_file = output_dir / f'{cube_name}_rmse_by_lead_time{suffix}.png'
    fig.savefig(output_file)
    plt.close(fig)
    print(f'Saved {output_file}', flush=True)


def plot_field(field_name, normalized=False, norm_type='std'):
    """Generate all plots for a field."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    
    print(f'Loading RMSE data for {field_name}...', flush=True)
    
    # Load raw RMSE data: {exp_name: {date: {lead_time: [values]}}}
    data = plot_utils.load_rmse_by_init(cube_name)
    
    if not data or not any(data.values()):
        raise FileNotFoundError(f'No RMSE data found for {field_name}')
    
    # If normalizing, load control std and normalize
    if normalized:
        print(f'Loading control standard deviation data...', flush=True)
        
        # Need to handle multiple lead times - aggregate ctrl std across them
        lead_times = query_data.lead_times
        ctrl_std_all = {}
        ctrl_std_found = False
        
        for lead in lead_times:
            try:
                ctrl_std_lead = plot_utils.load_ctrl_std(cube_name, lead)
                ctrl_std_found = True
                for date, (mean, std) in ctrl_std_lead.items():
                    if date not in ctrl_std_all:
                        ctrl_std_all[date] = []
                    ctrl_std_all[date].append((mean, std))
            except FileNotFoundError:
                pass
        
        if not ctrl_std_found:
            raise FileNotFoundError(f'No control std data found for any lead time for {field_name}')
        
        # Aggregate across lead times (average all available lead time data for each date)
        ctrl_std = {}
        for date, values in ctrl_std_all.items():
            means = [v[0] for v in values]
            stds = [v[1] for v in values]
            ctrl_std[date] = (np.mean(means), np.mean(stds))
        
        # Normalize
        data = plot_utils.normalize_rmse(data, ctrl_std, norm_type=norm_type)
    
    # Generate plots
    print(f'Generating plots...', flush=True)
    plot_overall(field_name, data, normalized=normalized, norm_type=norm_type)
    plot_by_date(field_name, data, normalized=normalized, norm_type=norm_type)
    plot_by_lead_time(field_name, data, normalized=normalized, norm_type=norm_type)
    
    print(f'Done with {field_name}', flush=True)


def main():
    parser = argparse.ArgumentParser(description='Generate RMSE plots for a field')
    parser.add_argument('field', help='Field name')
    parser.add_argument('--normalized', action='store_true', help='Plot normalized RMSE')
    parser.add_argument('--norm-type', default='std', choices=['std', 'mean'],
                        help='Normalization type: divide by control std or mean (default: std)')
    args = parser.parse_args()
    
    rmse_config.get_field_config(args.field)
    plot_field(args.field, normalized=args.normalized, norm_type=args.norm_type)


if __name__ == '__main__':
    main()
