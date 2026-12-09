#!/usr/bin/env bash

MAX_PARALLEL=3 bash jobs/submit_plot_fields.sh plot/plot_wind_speed.py -e o-aa864
MAX_PARALLEL=3 bash jobs/submit_plot_fields.sh plot/plot_wind_speed.py -e o-aa865
MAX_PARALLEL=3 bash jobs/submit_plot_fields.sh plot/plot_wind_speed.py -e o-aa866
MAX_PARALLEL=3 bash jobs/submit_plot_fields.sh plot/plot_wind_speed.py -e o-aa867
MAX_PARALLEL=3 bash jobs/submit_plot_fields.sh plot/plot_wind_speed.py -e o-aa868

# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_rainfall.py -e o-aa864
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_rainfall.py -e o-aa865
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_rainfall.py -e o-aa866
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_rainfall.py -e o-aa867
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_rainfall.py -e o-aa868

# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_air_temperature.py -e o-aa864
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_air_temperature.py -e o-aa865
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_air_temperature.py -e o-aa866
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_air_temperature.py -e o-aa867
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_air_temperature.py -e o-aa868

# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_pressure.py -e o-aa864
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_pressure.py -e o-aa865
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_pressure.py -e o-aa866
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_pressure.py -e o-aa867
# MAX_PARALLEL=1 bash jobs/submit_plot_fields.sh plot/plot_pressure.py -e o-aa868