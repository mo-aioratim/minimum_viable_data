#!/usr/bin/env python
"""Plot zonal RMSE profiles from pre-computed CSVs."""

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
from utils import plot_utils


COLORS_OI = ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00']


def read_zonal_rmse(field_name, init, cycle, lead_time):
    """Return latitudes and {experiment: rmse array} for one init at one lead time."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    exp_names = list(config.experiments.keys())
    csv_file = config.plot_root / 'data' / config.sample_id / f'{cube_name}_zonal_rmse_by_init' / f'{init}.csv'

    lats = []
    rmse = {name: [] for name in exp_names}
    with open(csv_file, 'r', newline='') as f:
        for row in csv.DictReader(f):
            if int(row['lead_time_hours']) != lead_time:
                continue
            lats.append(float(row['latitude']))
            for name in exp_names:
                value = row.get(f'{name}_rmse')
                rmse[name].append(float(value) if value else np.nan)
    return np.array(lats), {name: np.array(v) for name, v in rmse.items()}


def plot_zonal(field_name, init, cycle, lead_time):
    """Plot zonal RMSE for one initialization at one lead time."""
    field_config = rmse_config.get_field_config(field_name)
    cube_name = field_config['cube_name']
    rmse_label = field_config['rmse_label']
    
    # Get zonal xlim from plot_config if available
    if hasattr(plot_config, 'VARIABLES') and field_name in plot_config.VARIABLES:
        var_config = plot_config.VARIABLES[field_name]
        zonal_xlim = var_config.get('zonal_rmse_xlim', None)
    else:
        zonal_xlim = None

    lats, rmse = read_zonal_rmse(field_name, init, cycle, lead_time)
    if len(lats) == 0:
        print(f'No data for {init} {cycle} lead {lead_time}h', flush=True)
        return

    fig, ax = plt.subplots(figsize=(6, 6), dpi=plot_config.dpi, layout='constrained')
    exp_names = list(config.experiments.keys())
    for i, (name, values) in enumerate(rmse.items()):
        ax.plot(values, lats, label=name, color=COLORS_OI[i % len(COLORS_OI)], linewidth=1.5)

    if zonal_xlim:
        ax.set_xlim(zonal_xlim)
    ax.set_ylim(-90, 90)
    ticks = np.arange(-90, 91, 15)
    ax.set_yticks(ticks, labels=[f'{t}°' for t in ticks])
    font_config.apply_xlabel(ax, rmse_label)
    font_config.apply_ylabel(ax, 'Latitude (°N)')
    ax.grid(alpha=0.3)
    ax.set_axisbelow(True)
    font_config.apply_legend(ax, loc='best', frameon=False)
    font_config.apply_tick_labels(ax)

    output_file = config.plot_root / 'plots' / config.sample_id / 'zonal' / f'{cube_name}_{init}_c{cycle}_t{lead_time:03d}.png'
    output_file.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_file)
    plt.close(fig)
    print(f'Saved {output_file}', flush=True)


def main():
    parser = argparse.ArgumentParser(description='Plot zonal RMSE for one initialization and lead time')
    parser.add_argument('field', help='Field name')
    parser.add_argument('--init', required=True, help='Initialization (e.g., 20251201T1200Z)')
    parser.add_argument('--cycle', default='1200Z', help='Cycle (default: 1200Z)')
    parser.add_argument('--lead-time', type=int, default=24, help='Lead time in hours (default: 24)')
    args = parser.parse_args()
    
    rmse_config.get_field_config(args.field)
    plot_zonal(args.field, args.init, args.cycle, args.lead_time)


if __name__ == '__main__':
    main()
