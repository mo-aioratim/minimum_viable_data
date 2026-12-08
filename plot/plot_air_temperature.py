import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config, plot_config
from utils import data_utils, plot_utils

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate air temperature difference plots')
    parser.add_argument('-e', '--exp-id', default='o-aa865', help='Experiment ID (default: o-aa865)')
    args = parser.parse_args()
    
    cfg = plot_config.get_var_config('air_temperature')
    exp_id = args.exp_id
    cube_name = cfg['cube_name']
    exp_root = data_utils.data_dir / exp_id / data_utils.sample_id
    ctrl_root = data_utils.data_dir / data_utils.ctrl_id / data_utils.sample_id
    inits = sorted(data_utils.available_ids(exp_root, '*/', 0) & data_utils.available_ids(ctrl_root, '*/', 0))
    
    out_dir = config.project_dir / 'outputs' / 'plots' / exp_id / data_utils.sample_id / cube_name
    out_dir.mkdir(parents=True, exist_ok=True)
    
    # Save colorbars
    for orientation in plot_config.cbar_layout:
        plot_utils.save_colorbar(cfg['levels'], cfg['cmap'], cfg['label'],
                           out_dir / f'colorbar_{orientation}.png', orientation)
        plot_utils.save_colorbar(cfg['diff_levels'], cfg['diff_cmap'], cfg['diff_label'],
                           out_dir / f'colorbar_difference_{orientation}.png', orientation)
    
    # Process each initialization
    for i, date_id in enumerate(inits, start=1):
        time_ids = (data_utils.available_times(exp_root / date_id, date_id)
                  & data_utils.available_times(ctrl_root / date_id, date_id))
        
        for time_id in sorted(time_ids, key=int):
            print(f'[{i}/{len(inits)}] {date_id} T{int(time_id):+d} h', flush=True)
            save_dir = out_dir / date_id / time_id
            
            # Load air temperature cubes (filtering by STASH code)
            cube_exp = data_utils.load_air_temperature_1p5m(exp_id, date_id, time_id)
            cube_ctrl = data_utils.load_air_temperature_1p5m(data_utils.ctrl_id, date_id, time_id)
            
            # Extract air temperature at 1.5m for the correct lead time
            plot_exp = data_utils.extract_air_temperature_at_lead_time(cube_exp, date_id, time_id)
            plot_ctrl = data_utils.extract_air_temperature_at_lead_time(cube_ctrl, date_id, time_id)
            plot_diff = plot_exp - plot_ctrl
            
            date_label = datetime.strptime(date_id, '%Y%m%dT%H%MZ').strftime('%d %B %Y %H:%M UTC')
            title = f'{date_label} | T{int(time_id):+d} h'
            save_dir.mkdir(parents=True, exist_ok=True)
            
            plot_utils.save_map(plot_ctrl, cfg['levels'], cfg['cmap'], f'Control | {title}', 
                          save_dir / 'control.png')
            plot_utils.save_map(plot_exp, cfg['levels'], cfg['cmap'], f'Experiment | {title}', 
                          save_dir / 'experiment.png')
            plot_utils.save_map(plot_diff, cfg['diff_levels'], cfg['diff_cmap'], f'Experiment - Control | {title}',
                          save_dir / 'difference.png')
    
    print('Done')
