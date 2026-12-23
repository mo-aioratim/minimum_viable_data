#!/bin/bash -l
#SBATCH --qos=normal
#SBATCH --ntasks=1
#SBATCH --ntasks-per-core=1
#SBATCH --time=04:00:00
#SBATCH --mem=4G
#SBATCH --output=mvd_atmos_by_date-%j.out
#SBATCH --error=mvd_atmos_by_date-%j.err
#SBATCH --job-name=mvd-atmos-date

# Atmospheric data retrieval for MVD analysis (date range version)
# Accepts optional date range for parallel execution
#
# Usage: sbatch get_atmos_by_date_sbatch.sh <exp_id> [start_date] [end_date]
# Examples:
#   sbatch get_atmos_by_date_sbatch.sh o-aa865
#   sbatch get_atmos_by_date_sbatch.sh o-aa562 20251227 20251231
#   sbatch get_atmos_by_date_sbatch.sh o-aa562 20260101 20260131
#
# Monitor progress:
#   sacct | grep mvd-atmos-date
#   tail -f mvd_atmos_by_date-*.out

set -euo pipefail

# Suppress thread warnings
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

echo "=== SBATCH Environment ==="
echo "SLURM_NTASKS=$SLURM_NTASKS"
echo "SLURM_NTASKS_PER_CORE=$SLURM_NTASKS_PER_CORE"
echo "SLURM_JOB_ID=$SLURM_JOB_ID"
echo "SLURM_SUBMIT_DIR=$SLURM_SUBMIT_DIR"
echo ""

# Job parameters
exp_id=${1:-o-aa865}
start_date=${2:-20251202}
end_date=${3:-20260228}
script_dir="$SLURM_SUBMIT_DIR"

echo "=== Job Configuration ==="
echo "Experiment ID: $exp_id"
echo "Date range: $start_date to $end_date"
echo "Script directory: $script_dir"
echo "Start time: $(date)"
echo ""

# Change to script directory (where moo/moose commands are available)
cd "$script_dir"

# Run the date-range download
echo "=== Starting Download ==="
bash "$script_dir/get_atmos_by_date.sh" "$exp_id" "$start_date" "$end_date"

echo ""
echo "=== Job Complete ==="
echo "End time: $(date)"
