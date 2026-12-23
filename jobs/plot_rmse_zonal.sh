#!/usr/bin/env bash
set -euo pipefail

module load scitools/default-current

python plot/plot_rmse_zonal.py air_temperature --init 20251201T1200Z --lead-time 24
python plot/plot_rmse_zonal.py air_pressure_at_sea_level --init 20251201T1200Z --lead-time 24
python plot/plot_rmse_zonal.py 10m_wind_speed --init 20251201T1200Z --lead-time 24
python plot/plot_rmse_zonal.py convective_rainfall_flux --init 20251201T1200Z --lead-time 24
