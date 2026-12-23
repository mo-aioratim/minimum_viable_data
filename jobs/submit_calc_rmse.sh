#!/bin/bash
# Submit RMSE calculation jobs as a parallel array
# Usage: bash submit_calc_rmse.sh <calc_script> <field_name> [--start-date YYYYMMDD] [--end-date YYYYMMDD]
# Examples:
#   bash submit_calc_rmse.sh calc/calc_rmse_global.py air_pressure_at_sea_level
#   bash submit_calc_rmse.sh calc/calc_rmse_global.py air_pressure_at_sea_level --start-date 20251227 --end-date 20251231
#   bash submit_calc_rmse.sh calc/calc_rmse_zonal.py air_temperature --start-date 20260101 --end-date 20260131
#   MAX_PARALLEL=5 bash submit_calc_rmse.sh calc/calc_rmse_global.py convective_rainfall_flux

set -euo pipefail

calc_script="${1:-}"
field="${2:-}"
start_date=""
end_date=""

if [[ -z "$calc_script" ]] || [[ -z "$field" ]]; then
    echo "Usage: bash submit_calc_rmse.sh <calc_script> <field_name> [--start-date YYYYMMDD] [--end-date YYYYMMDD]"
    echo "Examples:"
    echo "  bash submit_calc_rmse.sh calc/calc_rmse_global.py air_pressure_at_sea_level"
    echo "  bash submit_calc_rmse.sh calc/calc_rmse_global.py air_pressure_at_sea_level --start-date 20251227 --end-date 20251231"
    exit 1
fi

# Parse optional date range parameters
shift 2
while [[ $# -gt 0 ]]; do
    case "$1" in
        --start-date)
            start_date="$2"
            shift 2
            ;;
        --end-date)
            end_date="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Check if script exists
if [[ ! -f "$calc_script" ]]; then
    echo "Error: Calculation script not found: $calc_script"
    exit 1
fi

# Convert script to absolute path before changing directories
calc_script=$(cd "$(dirname "$calc_script")" && pwd)/$(basename "$calc_script")

eval "$(conda shell.bash hook)"
conda activate example_env
cd "$(dirname "$0")"

script_base=$(basename "$calc_script" .py)
log_dir="logs/${script_base}/${field}"
mkdir -p "$log_dir"

# Get initializations based on whether date range is provided
echo "Querying initializations for field: $field..."
inits_file="${log_dir}/inits_$(date +%Y%m%dT%H%M%S).txt"

if [[ -z "$start_date" ]] || [[ -z "$end_date" ]]; then
    # Use original behavior: only complete initializations
    python -c "import sys; sys.path.insert(0, '..'); from utils import query_data; inits = query_data.exist_complete(); [print(i) for i in inits]" > "$inits_file"
    query_mode="complete"
else
    # Use date range: all initializations in that range
    python -c "import sys; sys.path.insert(0, '..'); from utils import query_data; inits = query_data.exist_in_date_range('$start_date', '$end_date'); [print(i) for i in inits]" > "$inits_file"
    query_mode="date range ($start_date to $end_date)"
fi

n=$(wc -l < "$inits_file")

if (( n == 0 )); then
    echo "No initializations available for $query_mode"
    exit 1
fi

# Submit array job: one task per initialization
array_id=$(sbatch --parsable --array=1-"$n"%"${MAX_PARALLEL:-10}" \
    --output="${log_dir}/%A_%a.out" \
    --error="${log_dir}/%A_%a.err" \
    calc_rmse.sh "$calc_script" "$field" "$inits_file")
array_id=${array_id%%;*}

echo "Calculation script:   $calc_script"
echo "Field:               $field"
echo "Query mode:          $query_mode"
echo "$n initializations"
echo "Array job:           $array_id"
echo "Max parallel tasks:  ${MAX_PARALLEL:-10}"
echo "Logs:                $log_dir/"
