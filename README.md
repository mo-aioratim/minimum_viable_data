# RMSE Analysis Refactor

A clean, modular pipeline for computing and plotting RMSE comparison between UM forecast experiments and control runs.

## Setup

```bash
module load scitools/default-current
```

Configure `refactor/config/config.py`:
- `ctrl_id`: Control run ID (e.g., `o-aa562`)
- `experiments`: Dict mapping experiment names to run IDs
- `data_dir`: Input data directory
- `sample_id`: Sample identifier for organizing outputs
- `project_dir`: Points to refactor root; outputs go to `refactor/outputs/`

## Directory Structure

```
refactor/
├── calc/              # RMSE calculation scripts
│   ├── calc_rmse_global.py      # Global spatial RMSE by initialization
│   └── calc_rmse_zonal.py       # Zonal RMSE profiles by initialization
├── plot/              # Plotting scripts (read pre-computed CSVs)
│   ├── plot_rmse_global.py      # Plot global RMSE by lead time
│   ├── plot_rmse_normalized.py  # Plot normalized RMSE by date
│   └── plot_rmse_zonal.py       # Plot zonal profiles
├── config/            # Configuration
│   ├── config.py      # Project paths and experiment IDs
│   ├── plot_config.py # Plot styling and variable-specific settings
│   └── rmse_config.py # Field definitions and extraction logic
├── utils/             # Shared utilities
│   ├── data_utils.py        # Iris cube loading and preprocessing
│   ├── query_data.py        # Find available initializations
│   ├── rmse_utils.py        # Spatial RMSE calculation
│   └── plot_utils.py        # Plotting helpers
├── jobs/              # Job submission scripts
│   ├── calc_rmse.sh         # SBATCH worker for calc jobs
│   ├── submit_calc_rmse.sh  # Submit RMSE calc jobs
│   ├── plot_fields.sh       # SBATCH worker for plot jobs
│   └── submit_plot_fields.sh # Submit plot jobs
└── outputs/           # Generated outputs (not in git)
    ├── data/          # CSV results
    └── plots/         # PNG plots
```

## Workflow

### Step 1: Calculate RMSE

Compute RMSE for each initialization across all lead times (24–168 hours).

**Single initialization:**
```bash
python refactor/calc/calc_rmse_global.py air_pressure_at_sea_level --init 20251201T1200Z
python refactor/calc/calc_rmse_zonal.py air_pressure_at_sea_level --init 20251201T1200Z
```

**Batch via SBATCH:**
```bash
refactor/jobs/submit_calc_rmse.sh calc_rmse_global.py air_pressure_at_sea_level
refactor/jobs/submit_calc_rmse.sh calc_rmse_zonal.py air_pressure_at_sea_level
```

Outputs CSVs to `outputs/data/{sample_id}/{field}_rmse_global_by_init/` and `{field}_zonal_rmse_by_init/`.

### Step 2: Calculate Control Statistics

For normalized RMSE plots, compute control field spatial statistics (mean and std) per initialization:

**Single initialization:**
```bash
python refactor/calc/calc_ctrl_std.py air_pressure_at_sea_level --init 20251201T1200Z --lead-time 24
```

**Batch via SBATCH:**
```bash
refactor/jobs/submit_calc_rmse.sh calc_ctrl_std.py air_pressure_at_sea_level
```

Outputs per-init CSVs to `outputs/data/{sample_id}/{field}_control_std_by_init/`. The plotting script automatically aggregates these by date when needed.

### Step 3: Plot Results

**Global RMSE** (mean RMS across initializations by lead time):
```bash
python refactor/plot/plot_rmse_global.py air_pressure_at_sea_level
```
Output: `outputs/plots/{sample_id}/{cube_name}_rmse_global.png`

**Normalized RMSE** (experiment RMSE / control spatial std, by date):
```bash
python refactor/plot/plot_rmse_normalized.py air_pressure_at_sea_level --cycle 1200Z --lead-time 24
```
Outputs: `{cube_name}_normalized_by_date_*.png` and `{cube_name}_normalized_overall_*.png`

**Zonal profiles** (latitude cross-sections):
```bash
python refactor/plot/plot_rmse_zonal.py air_temperature --init 20251201T1200Z --lead-time 24
```
Output: `outputs/plots/{sample_id}/zonal/{cube_name}_{init}_*.png`

## Supported Fields

Defined in `config/rmse_config.py`:
- `air_pressure_at_sea_level` – Sea-level pressure
- `air_temperature` – Air temperature at 1.5m
- `10m_wind_speed` – 10m wind speed
- `convective_rainfall_flux` – Convective rainfall

## Notes

- **RMSE calculation**: Area-weighted spatial RMS difference (experiment vs control). Invalid/masked values excluded before computing.
- **Normalized RMSE**: Experiment RMSE divided by control spatial standard deviation (error magnitude relative to natural variability).
- **Zonal RMSE**: Per-latitude RMSE averaged over longitude.
- **Lead times**: Fixed at 24, 48, 72, ..., 168 hours.
- **Cycles**: 0000Z and 1200Z.
