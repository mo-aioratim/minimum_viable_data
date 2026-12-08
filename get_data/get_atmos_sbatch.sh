#!/bin/bash -l
#SBATCH --qos=normal
#SBATCH --ntasks=1
#SBATCH --ntasks-per-core=1
#SBATCH --time=04:00:00
#SBATCH --mem=4G
#SBATCH --output=mvd_atmos_download_direct-%j.out
#SBATCH --error=mvd_atmos_download_direct-%j.err
#SBATCH --job-name=mvd-atmos-direct

# Atmospheric data retrieval for MVD analysis (direct date iteration)
# Much faster than wildcard version for large date ranges
# Usage: sbatch get_atmos_sbatch.sh <exp_id>
# Example:
#   sbatch get_atmos_sbatch.sh o-aa865
#   sbatch get_atmos_sbatch.sh o-aa562
#
# Monitor progress:
#   sacct | grep mvd-atmos
#   tail -f mvd_atmos_download_direct-*.out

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
script_dir="$SLURM_SUBMIT_DIR"

echo "=== Job Configuration ==="
echo "Experiment ID: $exp_id"
echo "Script directory: $script_dir"
echo "Start time: $(date)"
echo ""

# Change to script directory (where moo/moose commands are available)
cd "$script_dir"

# Run the selective download (direct date iteration)
echo "=== Starting Download ==="
bash "$script_dir/get_atmos.sh" "$exp_id"

echo ""
echo "=== Job Complete ==="
echo "End time: $(date)"
