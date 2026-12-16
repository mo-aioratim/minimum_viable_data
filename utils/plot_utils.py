"""Plotting utilities."""

import sys
from pathlib import Path
import csv

import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, Normalize
import cartopy.crs as ccrs
import iris.plot as iplt
import numpy as np
import matplotlib.patheffects as path_effects

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config, plot_config, font_config


dpi = plot_config.dpi
cbar_fontsize = plot_config.cbar_fontsize
discrete_cbar = plot_config.discrete_cbar


def save_comparison(cube_ctrl, cube_exp, cube_diff, cfg, title, path, discrete=None):
    if discrete is None:
        discrete = discrete_cbar
    fig = plt.figure(figsize=(20, 4.5), dpi=dpi, layout='constrained')
    grid = fig.add_gridspec(1, 3, wspace=0.02)
    panels = (
        (cube_ctrl, 'Control', 0, False),
        (cube_exp, 'Experiment', 1, False),
        (cube_diff, 'Experiment - Control', 2, True),
    )
    try:
        for cube, panel_title, column, difference in panels:
            prefix = 'diff_' if difference else ''
            levels = cfg[f'{prefix}levels']
            cmap = plt.get_cmap(cfg[f'{prefix}cmap'])
            norm = BoundaryNorm(levels, cmap.N) if discrete else Normalize(levels[0], levels[-1])
            ax = fig.add_subplot(grid[0, column], projection=ccrs.PlateCarree())
            mesh = iplt.pcolormesh(cube, axes=ax, cmap=cmap, norm=norm)
            ax.coastlines(resolution='50m', linewidth=0.25)
            ax.set_title(panel_title, fontsize=font_config.SUBTITLE_FONTSIZE, pad=5)
            if column:
                cax = ax.inset_axes([1.03, 0, 0.035, 1])
                colorbar = fig.colorbar(
                    mesh, cax=cax, orientation='vertical',
                    boundaries=levels if discrete else None,
                    ticks=levels, spacing='uniform', extend='both',
                )
                colorbar.set_label(cfg[f'{prefix}label'], fontsize=cbar_fontsize)
                colorbar.ax.tick_params(labelsize=cbar_fontsize, length=4)
        fig.suptitle(title, fontsize=font_config.SUBTITLE_FONTSIZE)
        fig.savefig(path)
    finally:
        plt.close(fig)


def draw_wind_overlay(ax, x_wind, y_wind, overlay, cfg):
    """Draw geographic components, sorting longitudes across the map seam."""
    longitude = (x_wind.coord('longitude').points + 180) % 360 - 180
    latitude = x_wind.coord('latitude').points
    longitude, lon_indices = np.unique(longitude, return_index=True)
    lat_indices = np.argsort(latitude)
    latitude = latitude[lat_indices]
    if len(longitude) < 2 or len(latitude) < 2 or np.any(np.diff(latitude) <= 0):
        raise ValueError('Wind overlays require distinct latitude/longitude grid points')
    u = np.ma.masked_invalid(x_wind.data[np.ix_(lat_indices, lon_indices)])
    v = np.ma.masked_invalid(y_wind.data[np.ix_(lat_indices, lon_indices)])
    if overlay == 'streamlines':
        ax.streamplot(
            longitude, latitude, u, v, transform=ccrs.PlateCarree(),
            density=cfg['streamline_density'], color='lightgrey', linewidth=0.5,
            arrowsize=0.7,
        )
    elif overlay == 'vectors':
        lat_step = max(1, len(latitude) // cfg['vector_rows'])
        lon_step = max(1, len(longitude) // (2 * cfg['vector_rows']))
        arrows = ax.quiver(
            longitude[::lon_step], latitude[::lat_step],
            u[::lat_step, ::lon_step], v[::lat_step, ::lon_step],
            transform=ccrs.PlateCarree(), color='lightgrey',
            scale=cfg['vector_scale'], scale_units='width', width=0.002,
        )
        ax.quiverkey(
            arrows, 0.85, -0.08, cfg['vector_key_speed'],
            f"{cfg['vector_key_speed']:g} m/s", labelpos='E', coordinates='axes',
        )
    else:
        raise ValueError(f'Unknown wind overlay: {overlay}')


def draw_cyclone_track(ax, track):
    """Overlay a reference track and mark its position at the plot valid time."""

    line, = ax.plot(
        track['longitudes'], track['latitudes'], transform=ccrs.Geodetic(),
        color='black', linestyle='--', linewidth=1, zorder=5, label=track['label'],
    )
    line.set_path_effects([
        path_effects.Stroke(linewidth=2.5, foreground='white'), path_effects.Normal(),
    ])
    latitude, longitude = track['position']
    marker, = ax.plot(
        longitude, latitude, transform=ccrs.PlateCarree(), linestyle='none',
        marker='*', markersize=11, markerfacecolor='red', markeredgecolor='white',
        markeredgewidth=0.8, zorder=6, label='Position at valid time',
    )
    # if track.get('usa_pres') is not None:
    #     text = ax.text(longitude, latitude - 1.5, f"{track['usa_pres']:.0f} hPa", 
    #             transform=ccrs.PlateCarree(), fontsize=8, ha='center', color='white')
    #     text.set_path_effects([path_effects.Stroke(linewidth=2, foreground='black'), path_effects.Normal()])
    ax.legend(handles=[line, marker], loc='upper left', fontsize=7, framealpha=0.85)


def save_wind_field_comparison(
    x_ctrl, y_ctrl, x_exp, y_exp, cfg, title, path, overlay='streamlines',
):
    """Save speed shading with wind or component-difference overlays."""
    from utils import data_utils

    if overlay not in ('streamlines', 'vectors'):
        raise ValueError(f'Unknown wind overlay: {overlay}')
    speed_ctrl = data_utils.extract_10m_wind_speed(x_ctrl, y_ctrl)
    speed_exp = data_utils.extract_10m_wind_speed(x_exp, y_exp)
    panels = (
        (speed_ctrl, x_ctrl, y_ctrl, 'Control', False),
        (speed_exp, x_exp, y_exp, 'Experiment', False),
        (
            speed_exp - speed_ctrl, x_exp - x_ctrl, y_exp - y_ctrl,
            'Experiment - Control\n(overlay: component difference)', True,
        ),
    )
    fig = plt.figure(figsize=(20, 4.5), dpi=dpi, layout='constrained')
    grid = fig.add_gridspec(1, 3, wspace=0.02)
    try:
        for column, (speed, x_wind, y_wind, panel_title, difference) in enumerate(panels):
            prefix = 'diff_' if difference else ''
            levels = cfg[f'{prefix}levels']
            cmap = plt.get_cmap(cfg[f'{prefix}cmap'])
            norm = BoundaryNorm(levels, cmap.N) if discrete_cbar else Normalize(levels[0], levels[-1])
            ax = fig.add_subplot(grid[0, column], projection=ccrs.PlateCarree())
            mesh = iplt.pcolormesh(speed, axes=ax, cmap=cmap, norm=norm)
            ax.set_global()
            draw_wind_overlay(ax, x_wind, y_wind, overlay, cfg)
            ax.coastlines(resolution='50m', linewidth=0.25)
            ax.set_title(panel_title, fontsize=font_config.SUBTITLE_FONTSIZE, pad=5)
            if column:
                cax = ax.inset_axes([1.03, 0, 0.035, 1])
                colorbar = fig.colorbar(
                    mesh, cax=cax, orientation='vertical',
                    boundaries=levels if discrete_cbar else None,
                    ticks=levels, spacing='uniform', extend='both',
                )
                colorbar.set_label(cfg[f'{prefix}label'], fontsize=cbar_fontsize)
                colorbar.ax.tick_params(labelsize=cbar_fontsize, length=4)
        fig.suptitle(f'{title} | {overlay.capitalize()}', fontsize=font_config.SUBTITLE_FONTSIZE)
        fig.savefig(path)
    finally:
        plt.close(fig)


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
