"""Build the static case-study site: python build_tropical_cyclone_site.py."""

# From the repository root:
# python build_tropical_cyclone_site.py
# python -m http.server 8000 --bind 127.0.0.1 --directory outputs
# Open http://localhost:8000/html/tropical_cyclones/ (Ctrl+C stops the server).
# In remote VS Code, forward port 8000 using the Ports panel.

import html
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

from config import config, trop_cyclone_config


def collect_case(case_id, case, site_dir):
    """Index existing plots at the configured valid time, grouped by run."""
    valid_time = datetime.strptime(case['valid_time'], '%Y%m%dT%H%MZ')
    valid_id = valid_time.strftime('%Y%m%dT%H%MZ')
    plots_dir = config.project_dir / 'outputs' / 'plots'
    runs = list(config.experiments.items())
    control_dir = (
        plots_dir / config.ctrl_id / 'atmos_sample_02' / '10m_wind_field' / case_id / valid_id
    )
    if any(control_dir.glob('*/*/wind_rainfall.png')):
        runs.insert(0, ('Control', config.ctrl_id))

    experiments = []
    initializations = set()
    for name, run_id in runs:
        root = plots_dir / run_id / 'atmos_sample_02' / '10m_wind_field' / case_id / valid_id
        frames = {}
        for image in sorted(root.glob('*/*/wind_rainfall.png')):
            init_id = image.parent.parent.name
            init_time = datetime.strptime(init_id, '%Y%m%dT%H%MZ')
            lead = int(image.parent.name)
            if init_time + timedelta(hours=lead) != valid_time:
                raise ValueError(f'Initialization and lead do not match valid time: {image}')
            if init_id in frames:
                raise ValueError(f'Duplicate initialization for {run_id}: {image}')
            frames[init_id] = {
                'src': quote(Path(os.path.relpath(image, site_dir)).as_posix(), safe='/'),
                'lead': lead,
            }
        initializations.update(frames)
        experiments.append({'name': name, 'id': run_id, 'frames': frames})

    return {
        'name': case['name'],
        'validTime': valid_id,
        'extent': case['extent'],
        'initializations': sorted(initializations),
        'experiments': experiments,
    }


def main():
    cases = trop_cyclone_config.ALL_CASES
    if not cases:
        raise ValueError('No tropical cyclone cases configured')
    site_dir = config.project_dir / 'outputs' / 'html' / 'tropical_cyclones'
    template = (Path(__file__).parent / 'tropical_cyclone_viewer.html').read_text(encoding='utf-8')
    site_dir.mkdir(parents=True, exist_ok=True)
    for index, (case_id, case) in enumerate(cases.items()):
        data = collect_case(case_id, case, site_dir)
        navigation = '\n'.join(
            f'<a class="case-link{" active" if other_id == case_id else ""}" '
            f'href="{html.escape(quote(other_id + ".html"))}"'
            f'{" aria-current=page" if other_id == case_id else ""}>'
            f'{html.escape(other["name"])}</a>'
            for other_id, other in cases.items()
        )
        page = (
            template.replace('__CASE_TITLE__', html.escape(case['name']))
            .replace('__CASE_NAVIGATION__', navigation)
            .replace('__CASE_DATA__', json.dumps(data).replace('<', '\\u003c'))
        )
        page_path = site_dir / f'{case_id}.html'
        page_path.write_text(page, encoding='utf-8')
        if index == 0:
            (site_dir / 'index.html').write_text(page, encoding='utf-8')
        print(
            f'{page_path}: {len(data["initializations"])} initialization times, '
            f'{sum(len(run["frames"]) for run in data["experiments"])} images',
            flush=True,
        )

    print(f'Open {site_dir / "index.html"}')


if __name__ == '__main__':
    main()
