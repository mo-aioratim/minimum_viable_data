"""Mark each configured tropical cyclone's valid-time position on a global map."""

# From the repository root:
# python plot/plot_cyclone_location.py

import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import cartopy.crs as ccrs

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config, font_config, plot_config, trop_cyclone_config
from utils import data_utils


def main():
    fig = plt.figure(figsize=(14, 7), dpi=plot_config.dpi, layout='constrained')
    ax = fig.add_subplot(projection=ccrs.PlateCarree())
    ax.set_global()
    ax.stock_img()
    ax.coastlines(resolution='110m', linewidth=0.5)
    gridlines = ax.gridlines(
        draw_labels=True, linewidth=0.3, color='grey', alpha=0.5, linestyle=':',
    )
    gridlines.top_labels = False
    gridlines.right_labels = False

    for case in trop_cyclone_config.ALL_CASES.values():
        valid_time = data_utils.parse_forecast_valid_time(case['valid_time'])
        track = data_utils.load_ibtracs_track(
            config.project_dir / case['track']['file'], case['track']['sid'], valid_time,
        )
        latitude, longitude = track['position']
        name = case['name'].removeprefix('Tropical Cyclone ')
        ax.plot(
            longitude, latitude, transform=ccrs.PlateCarree(), linestyle='none',
            marker='*', markersize=12, markerfacecolor='red', markeredgecolor='black',
            zorder=5,
        )
        ax.annotate(
            f"{name}",
            xy=(longitude, latitude), xycoords=ccrs.PlateCarree()._as_mpl_transform(ax),
            xytext=(6, 6), textcoords='offset points', fontsize=font_config.SUBTITLE_FONTSIZE,
            zorder=6,
        )

    ax.set_title('Tropical cyclone positions at valid time', fontsize=font_config.SUBTITLE_FONTSIZE)
    save_path = config.project_dir / 'outputs' / 'plots' / 'cyclone_locations.png'
    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(save_path)
    plt.close(fig)
    print(f'Saved: {save_path}')


if __name__ == '__main__':
    main()
