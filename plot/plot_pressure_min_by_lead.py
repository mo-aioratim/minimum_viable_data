#!/usr/bin/env python
"""Plot minimum pressure difference (forecast - observed) vs lead time for tropical cyclones.

Plot one selected cyclone, or average configured cases when no case is supplied.
CASES_START is averaged separately from CASES, with 'start_' prefixed to all
three first-day average plot filenames. CASES retains the original filenames.
The top panel shows signed pressure difference and the bottom panel shows distance
(km) from the observed cyclone location to the predicted minimum location.
Missing forecasts are excluded from the averages at each experiment and lead time.
The all-case mode also plots percentages satisfying the pressure and distance
thresholds, separately and jointly, at each lead time. Threshold endpoints are
included. Joint percentages use only cases with both measurements available.
Reads saved CSVs only; first run calc/calc_pressure_min_by_lead.py.

Example usage:
    python plot/plot_pressure_min_by_lead.py
    python plot/plot_pressure_min_by_lead.py --case koto
"""

import argparse
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config, font_config, trop_cyclone_config
from utils import plot_utils

pressure_threshold = 20
distance_threshold = 200

def load_pressure_data_for_cyclone(case_key, case_info, all_experiments):
    """Read saved per-forecast results without loading forecasts or IBTrACS."""
    input_file = (
        config.plot_root / 'data' / 'atmos_sample_02' / 'pressure_min_by_lead'
        / f'{case_key}.csv'
    )
    if not input_file.is_file():
        raise FileNotFoundError(
            f'Missing {input_file}; run calc/calc_pressure_min_by_lead.py '
            f'--case {case_key} first'
        )
    result = {name: {} for name in all_experiments}
    observed_pres = None
    with input_file.open(newline='') as source:
        for row in csv.DictReader(source):
            exp_name = row['experiment']
            if exp_name not in all_experiments:
                continue
            if row['exp_id'] != all_experiments[exp_name] or row['valid_time'] != case_info['valid_time']:
                raise ValueError(
                    f'Stale configuration in {input_file}; rerun '
                    f'calc/calc_pressure_min_by_lead.py --case {case_key}'
                )
            observed_pres = float(row['observed_pressure_hpa'])
            result[exp_name][int(row['lead_time_hours'])] = {
                name: float(row[name])
                for name in ('pressure_min', 'min_lat', 'min_lon', 'distance_km')
            }
    if observed_pres is None:
        print(f'  No saved data for configured experiments in {input_file}', flush=True)
        return None
    return result, observed_pres


def compute_mean_pressure_data(case_results, all_experiments):
    """Return means and percentages within thresholds across available cases."""
    result = {}
    for exp_name in all_experiments:
        samples_by_lead = {}
        for pressure_data, observed_pres in case_results:
            for lead, data in pressure_data.get(exp_name, {}).items():
                samples_by_lead.setdefault(lead, []).append((
                    data['pressure_min'] - observed_pres, data['distance_km'],
                ))
        result[exp_name] = {}
        for lead, samples in samples_by_lead.items():
            differences = [diff for diff, _ in samples if np.isfinite(diff)]
            distances = [distance for _, distance in samples if np.isfinite(distance)]
            paired_samples = [
                (diff, distance) for diff, distance in samples
                if np.isfinite(diff) and np.isfinite(distance)
            ]
            mean_distance = np.mean(distances) if distances else np.nan
            result[exp_name][lead] = {
                'pressure_difference': np.mean(differences) if differences else np.nan,
                'distance_km': mean_distance,
                'pressure_percentage': (
                    100 * np.mean([abs(diff) <= pressure_threshold for diff in differences])
                    if differences else np.nan
                ),
                'distance_percentage': (
                    100 * np.mean([0 <= distance <= distance_threshold for distance in distances])
                    if distances else np.nan
                ),
                'joint_percentage': (
                    100 * np.mean([
                        abs(diff) <= pressure_threshold and 0 <= distance <= distance_threshold
                        for diff, distance in paired_samples
                    ])
                    if paired_samples else np.nan
                ),
            }
    return result


def plot_pressure_min_by_lead(case_key, case_info, pressure_data, observed_pres, 
                               all_experiments, output_dir, percentages=False):
    """Plot a case, mean errors, or percentages of cases within thresholds."""
    if pressure_data is None:
        return
    
    print(f'  Generating plot...', flush=True)
    colors = plot_utils.get_experiment_colors(list(all_experiments.keys()))
    lead_times = sorted({lead for exp_data in pressure_data.values() for lead in exp_data})
    
    if not lead_times:
        print(f'  No data to plot for {case_key}', flush=True)
        return
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 8), dpi=100, layout='constrained')
    
    for exp_name in all_experiments.keys():
        pressure_leads = []
        distance_leads = []
        diffs = []
        distances = []
        
        for lead in lead_times:
            if lead in pressure_data[exp_name]:
                data = pressure_data[exp_name][lead]
                diff = (
                    data['pressure_difference'] if observed_pres is None
                    else data['pressure_min'] - observed_pres
                )
                distance = data['distance_km']
                if percentages:
                    diff = data['pressure_percentage']
                    distance = data['distance_percentage']
                if np.isfinite(diff):
                    pressure_leads.append(lead)
                    diffs.append(diff)
                if np.isfinite(distance):
                    distance_leads.append(lead)
                    distances.append(distance)
        
        if pressure_leads:
            ax1.plot(
                pressure_leads, diffs,
                marker='o', label=exp_name, color=colors[exp_name],
                alpha=0.7, markersize=7, linewidth=1.5,
            )
        if distance_leads:
            ax2.plot(
                distance_leads, distances,
                marker='o', color=colors[exp_name],
                alpha=0.7, markersize=7, linewidth=1.5,
            )
    
    if not percentages:
        ax1.axhline(y=0, color='black', linestyle='--', linewidth=1, alpha=0.5)
    font_config.apply_ylabel(ax1, 'Pressure difference: forecast - observed (hPa)')
    ax1.set_ylim(-25, 25)
    ax1.grid(True, alpha=0.3)
    font_config.apply_legend(ax1, loc='best', frameon=False)
    
    case_name = case_info['name']
    title = case_name
    if observed_pres is not None:
        title += f'\nObserved min pressure: {observed_pres} hPa'
    else:
        font_config.apply_ylabel(ax1, 'Mean pressure: fcst - obs (hPa)')
    if percentages:
        font_config.apply_ylabel(ax1, f'% within +/-{pressure_threshold} hPa')
        ax1.set_ylim(0, 100)
        title = case_name
    font_config.apply_title(ax1, title)
    
    font_config.apply_xlabel(ax2, 'Lead time (hours)')
    font_config.apply_ylabel(ax2, 'Distance from actual cyclone center (km)')
    if observed_pres is None:
        font_config.apply_ylabel(ax2, 'Mean distance (km)')
    ax2.set_ylim(0, 1600)
    if percentages:
        font_config.apply_ylabel(ax2, f'% within {distance_threshold} km')
        ax2.set_ylim(0, 100)
    ax2.grid(True, alpha=0.3)
    
    ax1.set_xticks(lead_times)
    ax1.set_xticklabels([])
    ax2.set_xticks(lead_times)
    ax2.set_xticklabels([str(t) for t in lead_times])
    font_config.apply_tick_labels(ax1)
    font_config.apply_tick_labels(ax2)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    suffix = 'pressure_min_percentages' if percentages else 'pressure_min'
    output_file = output_dir / f'{case_key}_{suffix}.png'
    print(f'  Saving figure to {output_file}...', flush=True)
    fig.savefig(output_file, dpi=100)
    plt.close(fig)
    print(f'  Saved {output_file}', flush=True)


def plot_joint_percentage_by_lead(mean_data, all_experiments, output_dir, prefix=''):
    """Plot the percentage of paired cases satisfying both thresholds."""
    lead_times = sorted({lead for exp_data in mean_data.values() for lead in exp_data})
    if not lead_times:
        print('  No data to plot for joint percentages', flush=True)
        return

    colors = plot_utils.get_experiment_colors(list(all_experiments))
    fig, ax = plt.subplots(figsize=(11, 5), dpi=100, layout='constrained')
    for exp_name in all_experiments:
        exp_data = mean_data[exp_name]
        leads = [
            lead for lead in lead_times
            if lead in exp_data and np.isfinite(exp_data[lead]['joint_percentage'])
        ]
        if leads:
            ax.plot(
                leads, [exp_data[lead]['joint_percentage'] for lead in leads],
                marker='o', label=exp_name, color=colors[exp_name],
                alpha=0.7, markersize=7, linewidth=1.5,
            )

    font_config.apply_title(
        ax, f'{"First recorded day: " if prefix else ""}'
        f'Cyclone cases within +/-{pressure_threshold} hPa and 0-{distance_threshold} km',
    )
    font_config.apply_xlabel(ax, 'Lead time (hours)')
    font_config.apply_ylabel(ax, '% satisfying both thresholds')
    font_config.apply_legend(ax, loc='best', frameon=False)
    ax.set_ylim(0, 100)
    ax.set_xticks(lead_times, labels=[str(lead) for lead in lead_times])
    font_config.apply_tick_labels(ax)
    ax.grid(True, alpha=0.3)

    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f'{prefix}average_pressure_min_joint_percentage.png'
    fig.savefig(output_file, dpi=100)
    plt.close(fig)
    print(f'  Saved {output_file}', flush=True)


def main():
    import time

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--case', choices=trop_cyclone_config.ALL_CASES,
        help='Plot one configured cyclone; omit for separate minimum-pressure and first-day averages',
    )
    args = parser.parse_args()
    
    all_experiments = trop_cyclone_config.EXPERIMENTS
    output_base = config.project_dir / 'outputs' / 'plots' / 'pressure_min_by_lead'
    
    cyclones = (
        [(args.case, trop_cyclone_config.ALL_CASES[args.case])]
        if args.case is not None else list(trop_cyclone_config.ALL_CASES.items())
    )
    case_results = {'': [], 'start_': []}
    
    for case_idx, (case_key, case_info) in enumerate(cyclones, 1):
        start = time.time()
        print(f'[{case_idx}/{len(cyclones)}] Processing {case_key}...', flush=True)
        
        result = load_pressure_data_for_cyclone(case_key, case_info, all_experiments)
        
        if result is None:
            print(f'  Skipping {case_key} - no saved data', flush=True)
            print(f'  Time: {time.time() - start:.1f}s\n', flush=True)
            continue
        
        pressure_data, observed_pres = result
        if args.case is not None:
            output_dir = output_base / case_key
            plot_pressure_min_by_lead(case_key, case_info, pressure_data, observed_pres,
                                      all_experiments, output_dir)
        else:
            prefix = 'start_' if case_key in trop_cyclone_config.CASES_START else ''
            case_results[prefix].append(result)
        
        elapsed = time.time() - start
        print(f'  Time: {elapsed:.1f}s\n', flush=True)

    if args.case is None:
        if not any(case_results.values()):
            print('No saved cases available to average', flush=True)
            return
        for prefix, results in case_results.items():
            if not results:
                continue
            mean_data = compute_mean_pressure_data(results, all_experiments)
            title_prefix = 'First recorded day: ' if prefix else ''
            plot_pressure_min_by_lead(
                f'{prefix}average', {'name': f'{title_prefix}Mean across configured cyclone cases'},
                mean_data, None, all_experiments, output_base / 'average',
            )
            plot_pressure_min_by_lead(
                f'{prefix}average',
                {'name': f'{title_prefix}Percentage of available cyclone cases within thresholds'},
                mean_data, None, all_experiments, output_base / 'average',
                percentages=True,
            )
            plot_joint_percentage_by_lead(
                mean_data, all_experiments, output_base / 'average', prefix=prefix,
            )


if __name__ == '__main__':
    sys.exit(main())
