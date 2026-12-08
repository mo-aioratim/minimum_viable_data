#!/usr/bin/env python
"""Generate RMSE plots averaged across all fields (normalized only).

Creates overall, by-date, and by-lead-time plots for the multi-field mean normalized RMSE.
"""

import sys
from pathlib import Path
import argparse

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config, plot_config, rmse_config, font_config
from utils import plot_utils, query_data


def load_normalized_rmse_all_fields(norm_type='std'):
    """Load normalized RMSE for all fields.
    
    Returns:
        {field_name: {exp_name: {date: {lead_time: [values]}}}}
    """
    all_fields = {}
    fields_loaded = 0
    
    for field_name in rmse_config.FIELDS.keys():
        try:
            field_config = rmse_config.get_field_config(field_name)
            cube_name = field_config['cube_name']
            
            print(f'  Loading {field_name}...', flush=True)
            
            # Load raw RMSE
            data = plot_utils.load_rmse_by_init(cube_name)
            
            # Load control std for all lead times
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
                print(f'    Skipping {field_name}: no control std data found', flush=True)
                continue
            
            # Aggregate across lead times (average all available lead times)
            ctrl_std = {}
            for date, values in ctrl_std_all.items():
                means = [v[0] for v in values]
                stds = [v[1] for v in values]
                ctrl_std[date] = (np.mean(means), np.mean(stds))
            
            # Normalize
            normalized_data = plot_utils.normalize_rmse(data, ctrl_std, norm_type=norm_type)
            all_fields[field_name] = normalized_data
            
        except Exception as e:
            print(f'    Warning: Could not process {field_name}: {e}', flush=True)
            continue
    
    if not all_fields:
        raise ValueError('Could not load any field data')
    
    return all_fields


def aggregate_across_fields(all_fields_data):
    """Average normalized RMSE across fields.
    
    Args:
        all_fields_data: {field_name: {exp_name: {date: {lead_time: [values]}}}}
    
    Returns:
        {exp_name: {date: {lead_time: [mean_values]}}}
    """
    exp_names = list(config.experiments.keys())
    aggregated = {name: {} for name in exp_names}
    
    # Group all values by (exp, date, lead)
    for field_name, field_data in all_fields_data.items():
        for exp_name in exp_names:
            for date, lead_data in field_data[exp_name].items():
                if date not in aggregated[exp_name]:
                    aggregated[exp_name][date] = {}
                for lead, values in lead_data.items():
                    if lead not in aggregated[exp_name][date]:
                        aggregated[exp_name][date][lead] = []
                    aggregated[exp_name][date][lead].extend(values)
    
    return aggregated


def aggregate_across_inits(data_by_date_and_lead):
    """Average across initializations for each (date, lead) pair."""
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
    """Average across lead times for each date."""
    exp_names = list(aggregated_by_date_and_lead.keys())
    by_date = {name: {} for name in exp_names}
    
    for exp_name in exp_names:
        for date, lead_data in aggregated_by_date_and_lead[exp_name].items():
            values = list(lead_data.values())
            by_date[exp_name][date] = np.mean(values) if values else np.nan
    
    return by_date


def aggregate_by_lead(aggregated_by_date_and_lead):
    """Average across dates for each lead time."""
    exp_names = list(aggregated_by_date_and_lead.keys())
    by_lead = {name: {} for name in exp_names}
    
    for exp_name in exp_names:
        lead_dict = {}
        for date_data in aggregated_by_date_and_lead[exp_name].values():
            for lead, value in date_data.items():
                if lead not in lead_dict:
                    lead_dict[lead] = []
                lead_dict[lead].append(value)
        
        for lead, values in lead_dict.items():
            by_lead[exp_name][lead] = np.mean(values) if values else np.nan
    
    return by_lead


def plot_overall_multi_field(data, norm_type='std'):
    """Plot overall mean normalized RMSE across all fields."""
    exp_names = list(config.experiments.keys())
    
    # Aggregate across inits
    agg_by_date_lead = aggregate_across_inits(data)
    
    # Compute overall mean for each experiment
    overall = {}
    for exp_name in exp_names:
        all_values = []
        for date_data in agg_by_date_lead[exp_name].values():
            for value in date_data.values():
                if not np.isnan(value):
                    all_values.append(value)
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
    font_config.apply_ylabel(ax, f'Normalized RMSE (error / ctrl {norm_type})')
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    font_config.apply_tick_labels(ax)
    
    font_config.apply_title(ax, f'Multi-field Mean - Overall Normalized RMSE')
    
    output_dir = config.plot_root / 'plots' / config.sample_id
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f'multi_field_rmse_overall_normalized_{norm_type}.png'
    fig.savefig(output_file)
    plt.close(fig)
    print(f'Saved {output_file}', flush=True)


def plot_by_date_multi_field(data, norm_type='std'):
    """Plot by-date normalized RMSE across all fields."""
    exp_names = list(config.experiments.keys())
    
    # Aggregate across inits
    agg_by_date_lead = aggregate_across_inits(data)
    
    # Then average across lead times
    by_date = aggregate_by_lead(agg_by_date_lead)
    
    # Build data structure for plotting
    measure_by_date = {name: {} for name in exp_names}
    all_dates = set()
    
    for exp_name in exp_names:
        for date, lead_data in agg_by_date_lead[exp_name].items():
            values = [v for v in lead_data.values() if not np.isnan(v)]
            if values:
                measure_by_date[exp_name][date] = values
            all_dates.add(date)
    
    all_dates = sorted(all_dates)
    
    if not all_dates:
        print(f'  No data for by-date plot', flush=True)
        return
    
    output_dir = config.plot_root / 'plots' / config.sample_id
    fig, ax = plt.subplots(figsize=(12, 5), dpi=plot_config.dpi, layout='constrained')
    
    measure_label = f'Normalized RMSE (error / ctrl {norm_type})'
    plot_utils.plot_by_date_bars(ax, all_dates, measure_by_date, exp_names, measure_label)
    
    font_config.apply_title(ax, f'Multi-field Mean - By Date Normalized RMSE')
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f'multi_field_rmse_by_date_normalized_{norm_type}.png'
    fig.savefig(output_file)
    plt.close(fig)
    print(f'Saved {output_file}', flush=True)


def plot_by_lead_time_multi_field(data, norm_type='std'):
    """Plot by-lead-time normalized RMSE across all fields."""
    exp_names = list(config.experiments.keys())
    lead_times = query_data.lead_times
    
    # Aggregate across inits
    agg_by_date_lead = aggregate_across_inits(data)
    
    # Build data structure for plotting
    measure_by_lead = {name: {} for name in exp_names}
    
    for exp_name in exp_names:
        for lead in lead_times:
            values = []
            for date_data in agg_by_date_lead[exp_name].values():
                if lead in date_data and not np.isnan(date_data[lead]):
                    values.append(date_data[lead])
            if values:
                measure_by_lead[exp_name][lead] = values
    
    output_dir = config.plot_root / 'plots' / config.sample_id
    fig, ax = plt.subplots(figsize=(10, 4.5), dpi=plot_config.dpi, layout='constrained')
    
    measure_label = f'Normalized RMSE (error / ctrl {norm_type})'
    plot_utils.plot_by_lead_time_bars(ax, lead_times, measure_by_lead, exp_names, measure_label)
    
    font_config.apply_title(ax, f'Multi-field Mean - By Lead Time Normalized RMSE')
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f'multi_field_rmse_by_lead_time_normalized_{norm_type}.png'
    fig.savefig(output_file)
    plt.close(fig)
    print(f'Saved {output_file}', flush=True)


def plot_all_fields(norm_type='std'):
    """Generate all multi-field plots."""
    print(f'Loading normalized RMSE for all fields...', flush=True)
    all_fields_data = load_normalized_rmse_all_fields(norm_type=norm_type)
    
    print(f'Aggregating across {len(all_fields_data)} fields...', flush=True)
    aggregated = aggregate_across_fields(all_fields_data)
    
    print(f'Generating plots...', flush=True)
    plot_overall_multi_field(aggregated, norm_type=norm_type)
    plot_by_date_multi_field(aggregated, norm_type=norm_type)
    plot_by_lead_time_multi_field(aggregated, norm_type=norm_type)
    
    print(f'Done', flush=True)


def main():
    parser = argparse.ArgumentParser(description='Generate multi-field averaged RMSE plots')
    parser.add_argument('--norm-type', default='std', choices=['std', 'mean'],
                        help='Normalization type: divide by control std or mean (default: std)')
    args = parser.parse_args()
    
    plot_all_fields(norm_type=args.norm_type)


if __name__ == '__main__':
    main()
