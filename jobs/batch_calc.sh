#!/usr/bin/env bash

# MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_ctrl_std.py convective_rainfall_flux --start-date 20260102 --end-date 20260228
# MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_ctrl_std.py air_pressure_at_sea_level --start-date 20260102 --end-date 20260228
# MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_ctrl_std.py 10m_wind_speed --start-date 20260102 --end-date 20260228
# MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_ctrl_std.py air_temperature --start-date 20260102 --end-date 20260228

# MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_rmse_global.py convective_rainfall_flux --start-date 20251201 --end-date 20260228
# MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_rmse_global.py air_pressure_at_sea_level --start-date 20251201 --end-date 20260228
# MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_rmse_global.py 10m_wind_speed --start-date 20251201 --end-date 20260228
# MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_rmse_global.py air_temperature --start-date 20251201 --end-date 20260228

MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_rmse_zonal.py convective_rainfall_flux --start-date 20251201 --end-date 20260228
MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_rmse_zonal.py air_pressure_at_sea_level --start-date 20251201 --end-date 20260228
MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_rmse_zonal.py 10m_wind_speed --start-date 20251201 --end-date 20260228
MAX_PARALLEL=5 bash jobs/submit_calc_rmse.sh calc/calc_rmse_zonal.py air_temperature --start-date 20251201 --end-date 20260228