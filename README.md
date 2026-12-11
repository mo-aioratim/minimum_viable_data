# Minimum Viable Data: UM Forecast Analysis

Tools for comparing Met Office UM forecast experiments against a control run. The project covers:

1. **RMSE analysis** – global, normalized and zonal RMSE by lead time and date.
2. **Field difference plots** – experiment minus control maps for each initialization.
3. **Tropical cyclone case studies** – regional wind and rainfall plots for every forecast valid at a chosen time, with an optional IBTrACS track overlay.
4. **Static HTML viewers** – browse existing plots without regenerating them.

## Setup

```bash
module load scitools/default-current
```

Edit `config/config.py`:
- `ctrl_id` and `experiments`: control and experiment run IDs
- `data_dir`: raw data root (`<data_dir>/<run_id>/<sample_id>/`)
- `sample_id`: sample used by the RMSE and field plotting workflows (`atmos_sample_01`)
- `project_dir`: repository root; outputs go to `outputs/`

Field definitions are in `config/rmse_config.py`, styling in `config/plot_config.py` and `config/font_config.py`, and cyclone cases in `config/trop_cyclone_config.py`.

## Directory Structure

```
calc/        RMSE and control-statistics calculations (write CSVs)
plot/        Plotting scripts
get_data/    MASS retrieval scripts and the IBTrACS track CSV
config/      Paths, experiments, fields, styling, cyclone cases
utils/       Shared loading, RMSE and plotting helpers
jobs/        SLURM submission scripts
outputs/     Generated CSVs, plots and HTML (not in git)
```

Two top-level scripts build the viewers: `build_global_forecast_site.py` and `build_tropical_cyclone_site.py`, each paired with an HTML template.

## Data Retrieval

Sample 01 (00Z and 12Z cycles, leads 24-168 h):
```bash
bash get_data/get_atmos.sh o-aa865
bash get_data/batch_get_atmos.sh   # all runs via SBATCH
```

Sample 02 (all four daily cycles) is fetched on demand by the cyclone plotting script. To fetch manually:
```bash
python get_data/get_forecast_at_time.py 20260106T1200Z -e o-aa865
```
Missing files are downloaded with `moo` into `<data_dir>/<run_id>/atmos_sample_02/<initialization>/`. Existing files are kept, and the script exits nonzero if any retrieval fails (for example during MASS outages).

## RMSE Workflow

Supported fields: `air_pressure_at_sea_level`, `air_temperature`, `10m_wind_speed`, `convective_rainfall_flux`.

**1. Calculate** (single initialization or SBATCH batch):
```bash
python calc/calc_rmse_global.py air_pressure_at_sea_level --init 20251201T1200Z
bash jobs/submit_calc_rmse.sh calc/calc_rmse_global.py air_pressure_at_sea_level
```
`calc_rmse_zonal.py` and `calc_ctrl_std.py` (control mean/std for normalization) work the same way. `jobs/batch_calc.sh` lists common batches.

**2. Plot:**
```bash
python plot/plot_rmse_field.py air_pressure_at_sea_level
python plot/plot_rmse_all_fields.py
python plot/plot_rmse_zonal.py air_temperature --init 20251201T1200Z --lead-time 24
```
CSVs go to `outputs/data/{sample_id}/` and plots to `outputs/plots/{sample_id}/`. Check each script's `--help` for options.

## Field Difference Plots

`plot_pressure.py`, `plot_air_temperature.py`, `plot_rainfall.py` and `plot_wind_speed.py` plot experiment-minus-control maps:
```bash
python plot/plot_wind_speed.py -e o-aa865
bash jobs/submit_plot_fields.sh plot/plot_wind_speed.py -e o-aa865
```
`jobs/batch_plot.sh` submits all experiments.

## Tropical Cyclone Case Studies

`plot/plot_tropical_cyclone.py` finds every forecast valid at one time (initialization = valid time minus lead; leads 24, 48, ..., 168 h), retrieves missing sample 02 files, and saves a three-panel figure per forecast: wind speed with streamlines, sea-level pressure (hPa), and convective rainfall.

```bash
python plot/plot_tropical_cyclone.py --case jenna -e o-aa865
python plot/plot_tropical_cyclone.py 20260101T0000Z -e o-aa865   # global, no case
```

- `-e` selects one run; the control (`o-aa562`) is an ordinary choice.
- Valid times must be 00, 06, 12 or 18Z (UTC).
- Cases in `config/trop_cyclone_config.py` define the name, valid time, region `(west, east, south, north)` and optional track.
- A case with a `track` entry draws the full IBTrACS `LAT`/`LON` path as a dashed line, with a red star at the valid time. The valid time must exist exactly in the track; nothing is interpolated.
- Output: `outputs/plots/<run_id>/atmos_sample_02/10m_wind_field/<case>/<valid>/<init>/<lead>/wind_rainfall.png`

To add a cyclone, download IBTrACS data into `get_data/tropical_cyclone/`, then add its `file` and `sid` to the case.

Query a CSV for configuration-ready cases without changing the configuration:
```bash
python get_data/query_tropical_cyclones.py get_data/tropical_cyclone/ibtracs_last3years.csv 20251201 20260228
```
This selects the minimum US central pressure (`USA_PRES`) date within the inclusive range, uses its exact 12Z position, and suggests full-track bounds plus 5 degrees. Missing pressure or 12Z positions produce warnings.

## HTML Viewers

The builders use only the standard library and link to existing PNGs. Rebuild after adding new plot paths.

```bash
python build_global_forecast_site.py        # outputs/forecasts/
python build_tropical_cyclone_site.py       # outputs/tropical_cyclones/
python -m http.server 8000 --bind 127.0.0.1 --directory outputs
```

Open `http://localhost:8000/forecasts/` or `http://localhost:8000/tropical_cyclones/`. On a remote VS Code session, forward port 8000. Serve `outputs/` itself, since pages reference sibling `plots/`.

- **Global viewer**: field pages with lead-time buttons and an initialization selector.
- **Cyclone viewer**: one page per case, with a slider across initialization times at the fixed valid time.

## Notes

- **RMSE**: area-weighted spatial RMS difference, with masked values excluded.
- **Normalized RMSE**: experiment RMSE divided by control spatial standard deviation.
- **Zonal RMSE**: per-latitude RMSE averaged over longitude.
- **Rainfall**: convective rainfall flux, shown in mm/day in the cyclone plots.
