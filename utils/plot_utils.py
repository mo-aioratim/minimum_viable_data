"""Plotting utilities."""

import csv
import sys
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, Normalize
import cartopy.crs as ccrs
import iris.plot as iplt
import numpy as np
import matplotlib.patheffects as path_effects

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config, plot_config, font_config, rmse_config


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


# RMSE Plotting Utilities

def get_experiment_colors(exp_names):
    """Return consistent colors, using black for the control experiment."""
    colors_oi = ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00']
    return {
        name: 'black' if name == 'Control' else colors_oi[i % len(colors_oi)]
        for i, name in enumerate(exp_names)
    }


def last_complete_csv_date(exp_name):
    """Return the last date (YYYYMMDD) in the plot range with RMSE for every plot lead time in every field."""
    start_date = rmse_config.PLOT_DATE_RANGE_START
    end_date = rmse_config.PLOT_DATE_RANGE_END
    required_leads = set(rmse_config.PLOT_LEAD_TIMES)
    complete = None
    for field_name in rmse_config.FIELDS_TO_PLOT:
        cube_name = rmse_config.get_field_config(field_name)['cube_name']
        input_dir = config.plot_root / 'data' / config.sample_id / f'{cube_name}_rmse_global_by_init'
        inits = set()
        for csv_file in input_dir.glob('????????T*.csv'):
            if not (start_date <= csv_file.stem[:8] <= end_date):
                continue
            with open(csv_file, 'r', newline='') as f:
                leads = {
                    int(row['lead_time_hours']) for row in csv.DictReader(f)
                    if row['experiment'] == exp_name
                }
            if required_leads <= leads:
                inits.add(csv_file.stem)
        complete = inits if complete is None else complete & inits
    return max(complete)[:8] if complete else None


def get_experiment_labels(exp_names):
    """Return display labels, adding the last complete data date for partial experiments."""
    labels = {}
    for name in exp_names:
        labels[name] = name
        if name in rmse_config.PARTIAL_EXPERIMENTS:
            last_date = last_complete_csv_date(name)
            if last_date:
                last = datetime.strptime(last_date, '%Y%m%d').strftime('%d %b %Y')
                labels[name] = f'{name} (data to {last})'
    return labels


def calculate_bar_widths(values, max_width=0.6, min_width=0.25):
    """Calculate bar widths inversely proportional to absolute value."""
    abs_vals = np.array([abs(v) if not np.isnan(v) else 0 for v in values])
    max_abs = np.max(abs_vals) if np.max(abs_vals) > 0 else 1.0
    min_abs = np.min(abs_vals[abs_vals > 0]) if np.any(abs_vals > 0) else max_abs
    
    widths = []
    for v in abs_vals:
        if v == 0 or np.isnan(v):
            w = max_width
        else:
            frac = (v - min_abs) / (max_abs - min_abs) if max_abs > min_abs else 0
            w = max_width - frac * (max_width - min_width)
        widths.append(w)
    return np.array(widths)


def plot_rmse_by_date_bars(ax, all_dates, rmse_by_date, exp_names):
    """Draw overlapping experiment bars for each initialization date."""
    colors = get_experiment_colors(exp_names)
    labels_added = set()

    for date_idx, date in enumerate(all_dates):
        date_experiments = [
            (name, rmse_by_date[date].get(name, np.nan))
            for name in exp_names
        ]
        date_experiments.sort(
            key=lambda item: abs(item[1]) if not np.isnan(item[1]) else 0,
            reverse=True,
        )
        widths = calculate_bar_widths([value for _, value in date_experiments])

        for zorder, ((name, value), width) in enumerate(zip(date_experiments, widths)):
            if np.isnan(value):
                continue
            label = name if name not in labels_added else ''
            ax.bar(
                [date_idx], [value], width, label=label, color=colors[name],
                edgecolor='black', linewidth=0.5, zorder=zorder,
            )
            labels_added.add(name)


def plot_rmse_overall_bars(
    ax, mean_rmse, exp_names, rmse_label, title, reverse=False,
):
    """Draw a sorted overall RMSE bar chart with experiment value labels."""
    sorted_experiments = sorted(
        mean_rmse.items(), key=lambda item: item[1], reverse=reverse,
    )
    names = [name for name, _ in sorted_experiments]
    values = [value for _, value in sorted_experiments]
    colors = get_experiment_colors(exp_names)
    labels = get_experiment_labels(names)

    x = np.arange(len(names))
    ax.bar(
        x, values, 0.6,
        color=[colors[name] for name in names],
        edgecolor='black', linewidth=0.5,
    )
    ax.set_xticks(x, labels=[labels[name] for name in names], rotation=45, ha='right', fontsize=10)
    ax.set_ylabel(rmse_label, fontsize=10)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=0.3)
    ax.set_title(title, fontsize=11, fontweight='semibold')

    for i, (name, value) in enumerate(sorted_experiments):
        ax.text(i, value, f'{value:.3f}', ha='center', va='bottom', fontsize=9)
