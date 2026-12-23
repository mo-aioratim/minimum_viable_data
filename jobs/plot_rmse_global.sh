#!/usr/bin/env bash
set -euo pipefail

module load scitools/default-current

echo "Plotting RMSE field by date..."
python plot/plot_rmse_field_by_date.py --measure raw
python plot/plot_rmse_field_by_date.py --measure normalized

echo "Plotting RMSE field by lead time..."
python plot/plot_rmse_field_by_lead.py

echo "Plotting RMSE field overall..."
python plot/plot_rmse_field_overall.py --measure raw
python plot/plot_rmse_field_overall.py --measure normalized

echo "Plotting all fields RMSE by lead time..."
python plot/plot_rmse_all_fields_by_lead.py

echo "Plotting all fields RMSE by date..."
python plot/plot_rmse_all_fields_by_date.py

echo "Plotting all fields RMSE overall..."
python plot/plot_rmse_all_fields_overall.py

echo "All RMSE plots completed successfully!"
