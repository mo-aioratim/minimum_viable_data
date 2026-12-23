"""Plot one run's wind, sea-level pressure and rainfall at a shared valid time."""

# From the repository root (UTC; automatically retrieves missing raw data):
# python plot/plot_tropical_cyclone.py 20260101T0000Z -e o-aa865
# python plot/plot_tropical_cyclone.py --case jenna -e o-aa865
# Cases with a configured track also show IBTrACS LAT/LON and the valid-time position.

import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path
import numpy as np
import matplotlib.patheffects as path_effects

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, Normalize
import cartopy.crs as ccrs
import iris.plot as iplt

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config, font_config, plot_config, trop_cyclone_config
from utils import data_utils, plot_utils


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'valid_time', nargs='?', type=data_utils.parse_forecast_valid_time,
        help='UTC valid time; overrides the configured time when --case is used',
    )
    parser.add_argument(
        '--case', choices=trop_cyclone_config.ALL_CASES,
        help='Use a configured tropical cyclone region and valid time',
    )
    parser.add_argument(
        '-e', '--exp-id', default='o-aa865',
        help='Run ID to plot (use o-aa562 for control)',
    )
    args = parser.parse_args()
    case = trop_cyclone_config.ALL_CASES[args.case] if args.case is not None else None
    if args.valid_time is None:
        if case is None:
            parser.error('Provide a UTC valid_time or select --case')
        args.valid_time = data_utils.parse_forecast_valid_time(case['valid_time'])
    extent = case['extent'] if case is not None else None
    region = {'longitude': extent[:2], 'latitude': extent[2:]} if extent is not None else None
    if case is not None:
        print(
            f"{case['name']} | Valid: {args.valid_time.isoformat()} | "
            f"Region (W, E, S, N): {extent}", flush=True,
        )
    track = None
    if case is not None and 'track' in case:
        track = data_utils.load_ibtracs_track(
            config.project_dir / case['track']['file'], case['track']['sid'], args.valid_time,
        )
        print(
            f"{track['label']}: {len(track['latitudes'])} positions; "
            f"valid-time centre (latitude, longitude): {track['position']}", flush=True,
        )
    forecasts = data_utils.find_all_forecasts_for_time(args.valid_time)
    missing = [
        f'{args.exp_id} {date_id} T+{int(time_id)}'
        for date_id, time_id in forecasts
        if data_utils.find_forecast_file(args.exp_id, date_id, time_id) is None
    ]
    if missing:
        print(f'Retrieving {len(missing)} missing forecasts before plotting...', flush=True)
        retrieval_script = config.project_dir / 'get_data' / 'get_forecast_at_time.py'
        try:
            subprocess.run(
                [
                    sys.executable, str(retrieval_script),
                    args.valid_time.strftime('%Y%m%dT%H%MZ'), '-e', args.exp_id,
                ],
                check=True,
            )
        except subprocess.CalledProcessError as error:
            parser.exit(
                1, f'Forecast retrieval failed (exit {error.returncode}); '
                'plotting has not started. See retrieval errors above.\n',
            )

    wind_cfg = plot_config.get_wind_field_config()
    pressure_cfg = plot_config.get_var_config('air_pressure_at_sea_level')
    rain_cfg = plot_config.get_var_config('convective_rainfall_flux')
    valid_id = args.valid_time.strftime('%Y%m%dT%H%MZ')
    out_dir = (
        config.project_dir / 'outputs' / 'plots' / args.exp_id / 'atmos_sample_02'
        / '10m_wind_field'
    )
    if args.case is not None:
        out_dir = out_dir / args.case
    out_dir = out_dir / valid_id
    for index, (date_id, time_id) in enumerate(forecasts, start=1):
        print(f'[{index}/{len(forecasts)}] {date_id} T+{int(time_id)} h', flush=True)
        x_wind, y_wind = data_utils.load_forecast_wind(args.exp_id, date_id, time_id)
        if region is not None:
            x_wind = x_wind.intersection(**region)
            y_wind = y_wind.intersection(**region)
        speed = data_utils.extract_10m_wind_speed(x_wind, y_wind)
        pressure = data_utils.load_forecast_field(
            args.exp_id, date_id, time_id, pressure_cfg['cube_name'], units='hPa',
        )
        rainfall = data_utils.load_forecast_field(
            args.exp_id, date_id, time_id, rain_cfg['cube_name'],
            units='kg m-2 s-1',
        ) * 86400
        if region is not None:
            pressure = pressure.intersection(**region)
            rainfall = rainfall.intersection(**region)
        init_label = datetime.strptime(date_id, '%Y%m%dT%H%MZ').strftime('%d %b %Y %H:%M UTC')
        valid_label = args.valid_time.strftime('%d %b %Y %H:%M UTC')
        title = (
            f'{args.exp_id} | Valid: {valid_label}\n'
            f'Initialized: {init_label} | T+{int(time_id)} h'
        )
        if case is not None:
            title = f"{case['name']} | {title}"
        save_dir = out_dir / date_id / time_id
        save_dir.mkdir(parents=True, exist_ok=True)
        panels = (
            (speed, wind_cfg, 'Wind speed + streamlines', 'streamlines'),
            (pressure, pressure_cfg, 'Sea-level pressure', None),
            (rainfall, rain_cfg, 'Convective rainfall', None),
        )
        fig = plt.figure(figsize=(20, 4.5), dpi=plot_config.dpi, layout='constrained')
        grid = fig.add_gridspec(1, 3, wspace=0.02)
        try:
            for column, (cube, cfg, panel_title, overlay) in enumerate(panels):
                levels = cfg['levels']
                cmap = plt.get_cmap(cfg['cmap'])
                norm = (
                    BoundaryNorm(levels, cmap.N) if plot_config.discrete_cbar
                    else Normalize(levels[0], levels[-1])
                )
                ax = fig.add_subplot(grid[0, column], projection=ccrs.PlateCarree())
                mesh = iplt.pcolormesh(cube, axes=ax, cmap=cmap, norm=norm)
                if extent is None:
                    ax.set_global()
                else:
                    ax.set_extent(extent, crs=ccrs.PlateCarree())
                if overlay is not None:
                    plot_utils.draw_wind_overlay(ax, x_wind, y_wind, overlay, wind_cfg)
                ax.coastlines(resolution='50m', linewidth=0.25)
                if track is not None:
                    plot_utils.draw_cyclone_track(ax, track)
                gridlines = ax.gridlines(
                    draw_labels=True, x_inline=False, y_inline=False,
                    linewidth=0.3, color='grey', alpha=0.5, linestyle=':',
                )
                gridlines.top_labels = False
                gridlines.right_labels = False
                gridlines.xlabel_style = {'size': plot_config.cbar_fontsize}
                gridlines.ylabel_style = {'size': plot_config.cbar_fontsize}
                ax.set_title(panel_title, fontsize=font_config.SUBTITLE_FONTSIZE, pad=5)
                cax = ax.inset_axes([1.03, 0, 0.035, 1])
                colorbar = fig.colorbar(
                    mesh, cax=cax, orientation='vertical',
                    boundaries=levels if plot_config.discrete_cbar else None,
                    ticks=levels, spacing='uniform', extend='both',
                )
                colorbar.set_label(cfg['label'], fontsize=plot_config.cbar_fontsize)
                colorbar.ax.tick_params(labelsize=plot_config.cbar_fontsize, length=4)

                # Label the minimum pressure and USA_PRES on the map
                if column == 1 and cube is pressure:  # Pressure panel only
                    min_idx = np.unravel_index(np.argmin(pressure.data), pressure.data.shape)
                    min_lat = pressure.coord('latitude').points[min_idx[0]]
                    min_lon = pressure.coord('longitude').points[min_idx[1]]
                    min_val = pressure.data[min_idx]
                    ax.plot(min_lon, min_lat, 'w*', markersize=5, transform=ccrs.PlateCarree(), zorder=5)
                    text = ax.text(min_lon, min_lat - 1, f'{min_val:.0f} hPa', transform=ccrs.PlateCarree(), 
                            fontsize=8, ha='center', color='white')
                    text.set_path_effects([path_effects.Stroke(linewidth=2, foreground='black'), path_effects.Normal()])
                    if track is not None and track.get('usa_pres') is not None:
                        text2 = ax.text(track['position'][1], track['position'][0]+1, f"{track['usa_pres']:.0f} hPa", 
                                transform=ccrs.PlateCarree(), fontsize=8, ha='center', color='white')
                        text2.set_path_effects([path_effects.Stroke(linewidth=2, foreground='black'), path_effects.Normal()])
    
            fig.suptitle(title, fontsize=font_config.SUBTITLE_FONTSIZE)
            fig.savefig(save_dir / 'wind_rainfall.png')
        finally:
            plt.close(fig)
    print(f'Done. Plots saved under: {out_dir}')


if __name__ == '__main__':
    main()
