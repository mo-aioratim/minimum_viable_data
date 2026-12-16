"""Build a standalone HTML site from existing forecast comparison plots."""

# From the repository root:
# python build_global_forecast_site.py
# python -m http.server 8000 --bind 127.0.0.1 --directory outputs
# Open http://localhost:8000/html/forecasts/ (Ctrl+C stops the server).
# In remote VS Code, forward port 8000 using the Ports panel.
# Uses config.sample_id; override with --sample SAMPLE. Rebuild after adding plots.

import argparse
import html
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

from config import config


FIELDS = {
    'Sea-level Pressure': 'air_pressure_at_sea_level',
    'Air Temperature 1.5m': 'air_temperature',
    'Convective Rainfall Flux': 'convective_rainfall_flux',
    '10m Wind Speed': '10m_wind_speed',
}


def collect_forecasts(sample, field_id, field_name, site_dir):
    """Index comparison images without loading, generating or copying plots."""
    initializations = set()
    experiments = []
    for name, run_id in config.dashboard_experiments.items():
        if name == 'Comparison (RMSE)':
            continue
        root = config.project_dir / 'outputs' / 'plots' / run_id / sample / field_id
        frames = {}
        for image in sorted(root.glob('*/*/comparison.png')):
            init_id = image.parent.parent.name
            init_time = datetime.strptime(init_id, '%Y%m%dT%H%MZ')
            lead = int(image.parent.name)
            if lead < 0:
                raise ValueError(f'Negative forecast lead: {image}')
            lead_id = f'{lead:03d}'
            by_lead = frames.setdefault(init_id, {})
            if lead_id in by_lead:
                raise ValueError(f'Duplicate initialization/lead for {run_id}: {image}')
            by_lead[lead_id] = {
                'src': quote(Path(os.path.relpath(image, site_dir)).as_posix(), safe='/'),
                'validTime': (init_time + timedelta(hours=lead)).strftime('%Y%m%dT%H%MZ'),
            }
        initializations.update(frames)
        experiments.append({'name': name, 'id': run_id, 'frames': frames})
    return {
        'name': field_name,
        'sample': sample,
        'initializations': sorted(initializations),
        'experiments': experiments,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--sample', default=config.sample_id,
        help='Plot sample to display (default: %(default)s)',
    )
    args = parser.parse_args()
    site_dir = config.project_dir / 'outputs' / 'html' / 'forecasts'
    template = (Path(__file__).parent / 'global_forecast_viewer.html').read_text(encoding='utf-8')
    site_dir.mkdir(parents=True, exist_ok=True)
    for index, (field_name, field_id) in enumerate(FIELDS.items()):
        data = collect_forecasts(args.sample, field_id, field_name, site_dir)
        navigation = '\n'.join(
            f'<a class="field-link{" active" if other_id == field_id else ""}" '
            f'href="{html.escape(quote(other_id + ".html"))}"'
            f'{" aria-current=page" if other_id == field_id else ""}>'
            f'{html.escape(name)}</a>'
            for name, other_id in FIELDS.items()
        )
        page = (
            template.replace('__FIELD_TITLE__', html.escape(field_name))
            .replace('__FIELD_NAVIGATION__', navigation)
            .replace('__FORECAST_DATA__', json.dumps(data).replace('<', '\\u003c'))
        )
        page_path = site_dir / f'{field_id}.html'
        page_path.write_text(page, encoding='utf-8')
        if index == 0:
            (site_dir / 'index.html').write_text(page, encoding='utf-8')
        count = sum(
            len(leads) for run in data['experiments'] for leads in run['frames'].values()
        )
        print(f'{page_path}: {len(data["initializations"])} initialization times, {count} images')
    print(f'Open {site_dir / "index.html"}')


if __name__ == '__main__':
    main()
