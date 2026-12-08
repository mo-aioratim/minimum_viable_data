#!/usr/bin/env bash
# Submit plot generation jobs as parallel array (one task per initialization)
# Usage: bash submit_plot_fields.sh <script.py> -e <exp_id>
# Examples:
#   bash submit_plot_fields.sh plot/plot_pressure.py -e o-aa865
#   bash submit_plot_fields.sh plot/plot_air_temperature.py -e o-aa867
#   MAX_PARALLEL=5 bash submit_plot_fields.sh plot/plot_wind_speed.py -e o-aa865

set -euo pipefail

script="${1:-}"

if [[ -z "$script" ]]; then
    echo "Usage: bash submit_plot_fields.sh <script.py> -e <exp_id>"
    exit 1
fi

# Check if script exists
if [[ ! -f "$script" ]]; then
    echo "Error: Script not found: $script"
    exit 1
fi

# Convert script to absolute path before changing directories
script=$(cd "$(dirname "$script")" && pwd)/$(basename "$script")

# Parse remaining arguments for -e <exp_id>
exp_id=""

while [[ $# -gt 1 ]]; do
    case "$2" in
        -e|--exp-id)
            exp_id="$3"
            shift 2
            ;;
        *)
            shift
            ;;
    esac
done

if [[ -z "$exp_id" ]]; then
    echo "Error: Experiment ID required. Use: bash submit_plot_fields.sh <script.py> -e <exp_id>"
    exit 1
fi

eval "$(conda shell.bash hook)"
conda activate example_env
cd "$(dirname "$0")"

script_base=$(basename "$script" .py)
log_dir="logs/${exp_id}/${script_base}"
mkdir -p "$log_dir"

# Get initializations for this experiment
echo "Querying initializations for $exp_id..."
inits_file="${log_dir}/inits_$(date +%Y%m%dT%H%M%S).txt"
python -c "import sys; sys.path.insert(0, '..'); from utils import query_data; inits = query_data.exist_ctrl_exp('$exp_id'); [print(i) for i in inits]" > "$inits_file"
n=$(wc -l < "$inits_file")

if (( n == 0 )); then
    echo "No initializations available for $exp_id"
    exit 1
fi

# Submit array job: one task per initialization
array_id=$(sbatch --parsable --array=1-"$n"%"${MAX_PARALLEL:-10}" \
    --output="${log_dir}/%A_%a.out" \
    --error="${log_dir}/%A_%a.err" \
    plot_fields.sh "$script" "$exp_id")
array_id=${array_id%%;*}

echo "Script:              $script"
echo "Experiment ID:       $exp_id"
echo "$n initializations"
echo "Array job:          $array_id"
echo "Max parallel tasks: ${MAX_PARALLEL:-10}"
echo "Logs:               $log_dir/"
