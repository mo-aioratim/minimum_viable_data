"""Plotting utilities."""

import sys
from pathlib import Path
from datetime import datetime
import csv

import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import BoundaryNorm, Normalize
import cartopy.crs as ccrs
import iris
import iris.plot as iplt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config, plot_config, font_config
from utils import data_utils


ctrl_id = config.ctrl_id
data_dir = config.data_dir
sample_id = config.sample_id
plot_root = config.plot_root
dpi = plot_config.dpi
cbar_layout = plot_config.cbar_layout
cbar_fontsize = plot_config.cbar_fontsize
discrete_cbar = plot_config.discrete_cbar


def save_map(cube, levels, cmap, title, path, discrete=None):
    """Save a map of a cube to a PNG file."""
    if discrete is None:
        discrete = discrete_cbar
    fig = plt.figure(figsize=(9, 5), dpi=dpi, layout='constrained')
    ax = fig.add_subplot(projection=ccrs.PlateCarree())
    cmap = plt.get_cmap(cmap)
    if discrete:
        norm = BoundaryNorm(levels, cmap.N)
        iplt.pcolormesh(cube, axes=ax, cmap=cmap, norm=norm)
    else:
        iplt.pcolormesh(cube, axes=ax, vmin=levels[0], vmax=levels[-1], cmap=cmap)
    ax.coastlines(resolution='50m', linewidth=0.25)
    ax.set_title(title, fontsize=font_config.SUBTITLE_FONTSIZE, fontweight='semibold', pad=5)
    fig.savefig(path)
    plt.close(fig)


def save_colorbar(levels, cmap, label, path, orientation, discrete=None):
    """Save a standalone colorbar to a PNG file."""
    if discrete is None:
        discrete = discrete_cbar
    figsize, rect = cbar_layout[orientation]
    cmap = plt.get_cmap(cmap)
    fig = plt.figure(figsize=figsize, dpi=dpi)
    cax = fig.add_axes(rect)
    if discrete:
        norm, boundaries = BoundaryNorm(levels, cmap.N), levels
    else:
        norm, boundaries = Normalize(levels[0], levels[-1]), None
    colorbar = fig.colorbar(
        ScalarMappable(norm=norm, cmap=cmap),
        cax=cax,
        orientation=orientation,
        boundaries=boundaries,
        ticks=levels,
        spacing='uniform',
        extend='both',
    )
    colorbar.set_label(label, fontsize=cbar_fontsize)
    colorbar.ax.tick_params(labelsize=cbar_fontsize, length=4)
    fig.savefig(path)
    plt.close(fig)


def make_plots(exp_id, cube_name, extract, levels, cmap, label, diff_levels, diff_cmap, diff_label,
               overwrite=True, var_name=None, discrete=None):
    """Save control/experiment/difference maps and colour bars for every common date and lead time.

    extract maps a loaded cube to the 2D cube to plot (e.g. selecting the surface, converting units).
    var_name picks one cube when several share cube_name (e.g. snowfall_flux).
    overwrite=False skips lead times whose plots already exist.
    Reads timestamped atmospheric FF files and plots on their native grid.
    """
    if discrete is None:
        discrete = discrete_cbar
    constraint = iris.NameConstraint(standard_name=cube_name, var_name=var_name) if var_name else cube_name
    exp_root = data_dir / exp_id / sample_id
    ctrl_root = data_dir / ctrl_id / sample_id
    date_ids = sorted(data_utils.available_ids(exp_root, '*/', 0) & data_utils.available_ids(ctrl_root, '*/', 0))
    if not date_ids:
        raise FileNotFoundError(f'No common atmospheric initialization folders in {exp_root} and {ctrl_root}')

    out_dir = config.project_dir / 'outputs' / 'plots' / exp_id / sample_id / cube_name
    out_dir.mkdir(parents=True, exist_ok=True)
    for orientation in cbar_layout:
        save_colorbar(levels, cmap, label, out_dir / f'colorbar_{orientation}.png', orientation,
                      discrete=discrete)
        save_colorbar(diff_levels, diff_cmap, diff_label,
                      out_dir / f'colorbar_difference_{orientation}.png', orientation,
                      discrete=discrete)

    for i, date_id in enumerate(date_ids, start=1):
        time_ids = (data_utils.available_times(exp_root / date_id, date_id)
                & data_utils.available_times(ctrl_root / date_id, date_id))
        for time_id in sorted(time_ids, key=int):
            print(f'[{i}/{len(date_ids)}] {date_id} T{int(time_id):+d} h', flush=True)
            save_dir = out_dir / date_id / time_id
            if not overwrite and all((save_dir / f'{name}.png').exists()
                                     for name in ('control', 'experiment', 'difference')):
                continue

            cube_exp = data_utils.load_cube(exp_id, date_id, time_id, constraint)
            cube_ctrl = data_utils.load_cube(ctrl_id, date_id, time_id, constraint)
            plot_exp, plot_ctrl = extract(cube_exp), extract(cube_ctrl)
            plot_diff = plot_exp - plot_ctrl

            date_label = datetime.strptime(date_id, '%Y%m%dT%H%MZ').strftime('%d %B %Y %H:%M UTC')
            title = f'{date_label} | T{int(time_id):+d} h'
            save_dir.mkdir(parents=True, exist_ok=True)
            save_map(plot_ctrl, levels, cmap, f'Control | {title}', save_dir / 'control.png', discrete=discrete)
            save_map(plot_exp, levels, cmap, f'Experiment | {title}', save_dir / 'experiment.png', discrete=discrete)
            save_map(plot_diff, diff_levels, diff_cmap, f'Experiment - Control | {title}',
                     save_dir / 'difference.png', discrete=discrete)
    print('Done')


# RMSE Plotting Utilities

def get_experiment_colors(exp_names):
    """Return consistent color map for experiment names."""
    colors_oi = ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00']
    return {name: colors_oi[i % len(colors_oi)] for i, name in enumerate(exp_names)}


def load_rmse_by_init(cube_name, lead_time=None):
    """Load all RMSE by-init CSVs and return aggregated data.
    
    Returns dict: {exp_name: {date: {lead_time: [rmse_values]}} or {date: rmse_value}}
    If lead_time is specified, filters to that lead time and stores single values.
    """
    rmse_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_rmse_global_by_init'
    
    if not rmse_dir.exists():
        raise FileNotFoundError(f'No RMSE data found in {rmse_dir}')
    
    exp_names = list(config.experiments.keys())
    
    if lead_time is None:
        # Load all lead times, return nested dict
        data = {name: {} for name in exp_names}
        
        for csv_file in sorted(rmse_dir.glob('*.csv')):
            with open(csv_file, 'r', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    exp_name = row['experiment']
                    date = row['initialization'][:8]
                    lead = int(row['lead_time_hours'])
                    rmse = float(row['rmse'])
                    
                    if exp_name not in data:
                        data[exp_name] = {}
                    if date not in data[exp_name]:
                        data[exp_name][date] = {}
                    if lead not in data[exp_name][date]:
                        data[exp_name][date][lead] = []
                    
                    data[exp_name][date][lead].append(rmse)
        return data
    else:
        # Load specific lead time, return flat dict
        data = {name: {} for name in exp_names}
        
        for csv_file in sorted(rmse_dir.glob('*.csv')):
            with open(csv_file, 'r', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if int(row['lead_time_hours']) == lead_time:
                        exp_name = row['experiment']
                        date = row['initialization'][:8]
                        rmse = float(row['rmse'])
                        
                        if exp_name not in data:
                            data[exp_name] = {}
                        if date not in data[exp_name]:
                            data[exp_name][date] = []
                        
                        data[exp_name][date].append(rmse)
        
        return data


def load_ctrl_std(cube_name, lead_time):
    """Load control standard deviation for a given lead time.
    
    Returns dict: {date: (mean, std)} where std is used for normalization.
    """
    ctrl_std_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_control_std_by_init_lead{lead_time:03d}'
    
    if not ctrl_std_dir.exists():
        raise FileNotFoundError(f'No control std data found in {ctrl_std_dir}')
    
    ctrl_data = {}
    
    for csv_file in sorted(ctrl_std_dir.glob('*.csv')):
        with open(csv_file, 'r', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                date = row['date']
                mean = float(row['spatial_mean'])
                std = float(row['spatial_std'])
                
                if date not in ctrl_data:
                    ctrl_data[date] = []
                ctrl_data[date].append((mean, std))
    
    # Aggregate by date (average the values across initializations)
    aggregated = {}
    for date, values in ctrl_data.items():
        means = [v[0] for v in values]
        stds = [v[1] for v in values]
        aggregated[date] = (np.mean(means), np.mean(stds))
    
    return aggregated


def normalize_rmse(rmse_data, ctrl_std_data, norm_type='std'):
    """Normalize RMSE by control standard deviation.
    
    Args:
        rmse_data: dict with structure {exp_name: {date: [values]}}
        ctrl_std_data: dict with structure {date: (mean, std)}
        norm_type: 'std' to divide by std, 'mean' to divide by mean
    
    Returns:
        dict with same structure as rmse_data, but normalized
    """
    exp_names = list(rmse_data.keys())
    norm_idx = 1 if norm_type == 'std' else 0
    
    normalized = {name: {} for name in exp_names}
    
    for exp_name in exp_names:
        for date, rmse_values in rmse_data[exp_name].items():
            if date in ctrl_std_data:
                norm_val = ctrl_std_data[date][norm_idx]
                if norm_val > 0:
                    normalized[exp_name][date] = [v / norm_val for v in rmse_values]
    
    return normalized


def calculate_bar_widths(values, max_width=0.3, min_width=0.25):
    """Calculate bar widths inversely proportional to absolute value."""
    abs_vals = np.array([abs(v) if v else 0 for v in values])
    max_abs = np.max(abs_vals) if np.max(abs_vals) > 0 else 1.0
    min_abs = np.min(abs_vals[abs_vals > 0]) if np.any(abs_vals > 0) else max_abs
    
    widths = []
    for v in abs_vals:
        if v == 0:
            w = max_width
        else:
            frac = (v - min_abs) / (max_abs - min_abs) if max_abs > min_abs else 0
            w = max_width - frac * (max_width - min_width)
        widths.append(w)
    return np.array(widths)


def plot_by_date_bars(ax, all_dates, measure_by_date, exp_names, measure_label):
    """Plot bars grouped by date, sorted by value within each date."""
    colors = get_experiment_colors(exp_names)
    x = np.arange(len(all_dates))
    max_width = 0.6
    
    labels_added = set()
    for date_idx, date in enumerate(all_dates):
        date_exps = [(name, np.mean(measure_by_date[name].get(date, [0]))) for name in exp_names]
        date_exps.sort(key=lambda x: abs(x[1]) if x[1] else 0, reverse=True)
        
        values = [v for _, v in date_exps]
        widths = calculate_bar_widths(values, max_width)
        
        for zorder, ((name, value), width) in enumerate(zip(date_exps, widths)):
            label = name if name not in labels_added else ""
            ax.bar([date_idx], [value], width, label=label, alpha=1.0, 
                   color=colors[name], edgecolor='black', linewidth=0.5, zorder=zorder)
            if name not in labels_added:
                labels_added.add(name)
    
    ax.set_xticks(x, labels=all_dates, rotation=45, ha='right')
    font_config.apply_xlabel(ax, 'Date (YYYYMMDD)')
    font_config.apply_ylabel(ax, measure_label)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    font_config.apply_legend(ax, loc='upper left', frameon=False)
    font_config.apply_tick_labels(ax)


def plot_by_lead_time_bars(ax, all_lead_times, measure_by_lead_time, exp_names, measure_label):
    """Plot bars side-by-side by lead time."""
    colors = get_experiment_colors(exp_names)
    x = np.arange(len(all_lead_times))
    width = 0.8 / len(exp_names)
    
    for i, name in enumerate(exp_names):
        values = [np.mean(measure_by_lead_time[name].get(lead, [0])) for lead in all_lead_times]
        ax.bar(x + (i - (len(exp_names) - 1) / 2) * width, values, width, label=name, color=colors[name])
    
    ax.set_xticks(x, labels=[str(lead) for lead in all_lead_times])
    font_config.apply_xlabel(ax, 'Forecast hour')
    font_config.apply_ylabel(ax, measure_label)
    ax.set_ylim(bottom=0)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    font_config.apply_legend(ax, fontsize=8)
    font_config.apply_tick_labels(ax)
