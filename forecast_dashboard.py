from datetime import datetime

import panel as pn
from config import config, plot_config
from param.parameterized import batch_call_watchers

pn.extension()

plots_dir = config.project_dir / 'outputs' / 'plots'
plot_root = plots_dir
refreshing_controls = False

# Field options (without RMSE)
fields = {
    'Sea-level Pressure': 'air_pressure_at_sea_level',
    'Air Temperature 1.5m': 'air_temperature',
    'Convective Rainfall Flux': 'convective_rainfall_flux',
    '10m Wind Speed': '10m_wind_speed',
}

# Experiment options (without comparison)
experiments_map = {name: run_id for name, run_id in config.dashboard_experiments.items()
                   if name != 'Comparison (RMSE)'}

content_width = 3200
select_width = 220
slider_width = 400
map_width = 480  # Increased to match colorbar height
map_height = map_width * 5 // 9
colorbar_width = 70
colorbar_height = 267


def subdirs(path, key=None):
    if not path.is_dir():
        return []
    return sorted((p.name for p in path.iterdir() if p.is_dir()), key=key)


def format_date(date_id, fmt):
    return datetime.strptime(date_id, '%Y%m%dT%H%MZ').strftime(f'{fmt} %H:%M UTC')


def plot_dir_for_field(field_name):
    return plot_root / field_name


header_select_css = [
    'select, option { color: #202124 !important; background-color: #ffffff !important; }'
]

field_select = pn.widgets.Select(
    name='Field', options=list(fields.keys()),
    value=next(iter(fields.keys())),
    width=select_width,
    stylesheets=header_select_css,
)

sample_select = pn.widgets.Select(
    name='Sample', options=[],
    width=select_width,
    stylesheets=header_select_css
)

date_slider = pn.widgets.DiscreteSlider(name='Date', width=slider_width)
lead_slider = pn.widgets.DiscreteSlider(name='Lead time', width=slider_width)

empty_state = pn.pane.Markdown(visible=False)

# Store experiment rows dynamically
experiment_rows = {}


def set_options(widget, options, value):
    global refreshing_controls
    previous = refreshing_controls
    refreshing_controls = True
    try:
        with batch_call_watchers(widget):
            widget.options = options
            widget.value = value
    finally:
        refreshing_controls = previous


def create_experiment_row(exp_name, field_name):
    """Create a row with: label | ctrl | exp | vcbar | diff | vcbar for one experiment."""
    exp_id = experiments_map[exp_name]
    
    panes = {
        'ctrl': pn.pane.PNG(width=map_width, height=map_height, margin=5),
        'exp': pn.pane.PNG(width=map_width, height=map_height, margin=5),
        'cbar': pn.pane.PNG(width=colorbar_width, height=colorbar_height, margin=0),
        'diff': pn.pane.PNG(width=map_width, height=map_height, margin=5),
        'cbar_diff': pn.pane.PNG(width=colorbar_width, height=colorbar_height, margin=0),
    }
    
    # Experiment label rotated vertically
    label = pn.pane.HTML(
        f'<div style="writing-mode: vertical-rl; transform: rotate(180deg); height: {map_height}px; display: flex; align-items: center; justify-content: center; font-weight: bold; font-size: 12px; white-space: nowrap; padding: 0 5px;">{exp_name}</div>',
        width=25,
        height=map_height + 20,
    )
    
    row = pn.Row(
        label,
        panes['ctrl'],
        panes['exp'],
        panes['cbar'],
        panes['diff'],
        panes['cbar_diff'],
        align='center',
        height=map_height + 20,
        margin=(5, 0),
        sizing_mode='stretch_width',
    )
    
    return {'row': row, 'panes': panes, 'exp_id': exp_id}


def update_all_experiments(event=None):
    if refreshing_controls or not date_slider.value or not lead_slider.value:
        return
    
    field_name = fields[field_select.value]
    date_id = date_slider.value
    time_id = lead_slider.value
    sample_val = sample_select.value
    
    if not sample_val:
        return
    
    for exp_name, exp_data in experiment_rows.items():
        panes = exp_data['panes']
        exp_id = exp_data['exp_id']
        
        # Paths for this experiment/field combination
        base_path = plots_dir / exp_id / sample_val / field_name / date_id / time_id
        
        panes['ctrl'].object = str(base_path / 'control.png') if (base_path / 'control.png').exists() else None
        panes['exp'].object = str(base_path / 'experiment.png') if (base_path / 'experiment.png').exists() else None
        panes['diff'].object = str(base_path / 'difference.png') if (base_path / 'difference.png').exists() else None


def update_leads(event=None):
    if refreshing_controls or not date_slider.value:
        return
    
    field_name = fields[field_select.value]
    sample_val = sample_select.value
    
    if not sample_val:
        return
    
    # Check one experiment to find available lead times
    for exp_name in experiments_map:
        exp_id = experiments_map[exp_name]
        lead_path = plots_dir / exp_id / sample_val / field_name / date_slider.value
        
        if lead_path.exists():
            time_ids = subdirs(lead_path, key=int)
            if time_ids:
                current = lead_slider.value
                set_options(lead_slider, {f'T{int(t):+d} h': t for t in time_ids},
                            current if current in time_ids else time_ids[0])
                update_all_experiments()
                return
    
    # No leads available
    empty_state.object = f'No plots available for {field_select.value}.'
    empty_state.visible = True
    lead_slider.visible = False


def update_field(event=None):
    if refreshing_controls:
        return
    
    field_name = fields[field_select.value]
    
    # Find available dates from any experiment
    sample_val = sample_select.value
    if not sample_val:
        empty_state.object = 'No sample selected'
        empty_state.visible = True
        date_slider.visible = False
        lead_slider.visible = False
        return
    
    available_dates = []
    
    for exp_name in experiments_map:
        exp_id = experiments_map[exp_name]
        field_path = plots_dir / exp_id / sample_val / field_name
        
        if field_path.exists():
            available_dates.extend(subdirs(field_path))
    
    available_dates = sorted(list(set(available_dates)))
    
    if not available_dates:
        empty_state.object = f'No plots available for {field_select.value}.'
        empty_state.visible = True
        date_slider.visible = False
        lead_slider.visible = False
        return
    
    empty_state.visible = False
    date_slider.visible = True
    lead_slider.visible = True
    
    # Update colorbars for all experiments
    for exp_name, exp_data in experiment_rows.items():
        exp_id = exp_data['exp_id']
        cbar_path = plots_dir / exp_id / sample_val / field_name
        
        exp_data['panes']['cbar'].object = str(cbar_path / 'colorbar_vertical.png') \
            if (cbar_path / 'colorbar_vertical.png').exists() else None
        exp_data['panes']['cbar_diff'].object = str(cbar_path / 'colorbar_difference_vertical.png') \
            if (cbar_path / 'colorbar_difference_vertical.png').exists() else None
    
    current = date_slider.value
    set_options(date_slider, {format_date(d, '%d %b %Y'): d for d in available_dates},
                current if current in available_dates else available_dates[0])
    update_leads()


def update_sample(event=None):
    if refreshing_controls:
        return
    update_field()


def update_experiment(event=None):
    # Rebuild experiment rows
    experiment_rows.clear()
    
    # Create rows for each experiment
    for exp_name in experiments_map:
        exp_data = create_experiment_row(exp_name, fields[field_select.value])
        experiment_rows[exp_name] = exp_data
    
    # Rebuild the content column
    experiment_content.objects = [row_data['row'] for row_data in experiment_rows.values()]
    
    update_field()


header_controls = pn.FlexBox(
    field_select, sample_select,
    flex_wrap='wrap', align_items='center', justify_content='flex-end',
    sizing_mode='stretch_width', margin=0,
)

controls = pn.Column(
    pn.FlexBox(date_slider, lead_slider, flex_wrap='wrap', sizing_mode='stretch_width'),
    pn.layout.Divider(margin=(0, 10)),
    sizing_mode='stretch_width',
    styles={'position': 'sticky', 'top': '0', 'z-index': '10',
            'background': 'var(--background-color, white)'},
)

experiment_content = pn.Column(sizing_mode='stretch_width')

content = pn.Column(
    controls,
    empty_state,
    experiment_content,
    sizing_mode='stretch_width',
)

field_select.param.watch(update_field, 'value')
sample_select.param.watch(update_sample, 'value')
date_slider.param.watch(update_leads, 'value')
lead_slider.param.watch(update_all_experiments, 'value')

# Initialize with samples and experiments
print(f"plots_dir: {plots_dir}")
print(f"plots_dir exists: {plots_dir.exists()}")
run_id = experiments_map[next(iter(experiments_map))]
print(f"run_id: {run_id}")
run_path = plots_dir / run_id
print(f"run_path: {run_path}")
print(f"run_path exists: {run_path.exists()}")
samples = subdirs(run_path)
print(f"Found samples: {samples}")

if samples:
    set_options(sample_select, samples, samples[0])
    sample_select.disabled = False
else:
    sample_select.disabled = True
    empty_state.object = f'No plots found. Looking in: {run_path}'
    empty_state.visible = True

update_experiment()

template = pn.template.FastListTemplate(
    title='Data Denial',
    header=[header_controls],
    main=[content],
    theme_toggle=False,
    raw_css=[
        '.pn-wrapper { overflow: visible !important; }',
        '#header { height: auto; min-height: 64px; flex-wrap: wrap; }',
        '#header-items { flex: 1; min-width: 0; }',
    ],
)
template.servable()

if __name__ == '__main__':
    template.show()

