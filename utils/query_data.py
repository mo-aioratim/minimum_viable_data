"""Query available initializations and lead times from forecast data."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config


cycles = ['0000Z', '1200Z']
lead_times = list(range(24, 169, 24))

runs = {'Control': config.ctrl_id, **config.experiments}


def complete_dates(run_id, cycle, leads=None):
    """Return complete dates for a run and cycle with all required lead times."""
    if leads is None:
        leads = lead_times
    root = config.data_dir / run_id / config.sample_id
    dates = []
    for folder in sorted(root.glob(f'????????T{cycle}')):
        init = folder.name
        if all((folder / f'{init}_glm_t{lead:03d}.ff').is_file() for lead in leads):
            dates.append(init[:8])
    return dates


def exist_ctrl_exp(exp_id):
    """Return initializations that exist in both control and given experiment (any lead times)."""
    exp_root = config.data_dir / exp_id / config.sample_id
    ctrl_root = config.data_dir / config.ctrl_id / config.sample_id
    
    exp_inits = {p.name for p in exp_root.glob('*/')}
    ctrl_inits = {p.name for p in ctrl_root.glob('*/')}
    
    return sorted(exp_inits & ctrl_inits)


def exist_complete(cycles_list=None, leads=None):
    """Return initializations with every lead time in every run."""
    if cycles_list is None:
        cycles_list = cycles
    if leads is None:
        leads = lead_times
    
    common = None
    for run_id in runs.values():
        inits = {f'{date}T{cycle}' for cycle in cycles_list for date in complete_dates(run_id, cycle, leads)}
        common = inits if common is None else common & inits
    return sorted(common) if common else []


def exist_in_date_range(start_date, end_date, cycles_list=None):
    """Return all initializations in date range that exist in any run."""
    # This is a bit of an odd way of doing it, but it works for now: we check each folder's date against the range.
    if cycles_list is None:
        cycles_list = cycles
    
    inits = set()
    for run_id in runs.values():
        for cycle in cycles_list:
            root = config.data_dir / run_id / config.sample_id
            for folder in sorted(root.glob(f'????????T{cycle}')):
                date = folder.name[:8]
                if start_date <= date <= end_date:
                    inits.add(folder.name)
    
    return sorted(inits) if inits else []


def print_complete_summary(cycles_list=None, leads=None, verbose=False):
    """Print a summary of which initializations are complete across all runs."""
    if cycles_list is None:
        cycles_list = cycles
    if leads is None:
        leads = lead_times
    
    if verbose:
        print(f'Sample: {config.sample_id}')
        print(f'Lead times: {", ".join(str(lead) for lead in leads)}')
    
    for cycle in cycles_list:
        if verbose:
            print(f'\n{cycle}')
        common = None
        for name, run_id in runs.items():
            dates = complete_dates(run_id, cycle, leads)
            common = set(dates) if common is None else common & set(dates)
            if verbose:
                print(f'  {name} ({run_id}): {len(dates)} complete')
                print(f'    {", ".join(dates) or "none"}')
        if verbose:
            print(f'  Complete in all runs: {len(common)}')
            print(f'    {", ".join(sorted(common)) or "none"}')


if __name__ == '__main__':
    print_complete_summary(verbose=True)
