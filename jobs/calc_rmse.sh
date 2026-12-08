#!/bin/bash -l
#SBATCH --qos=normal
#SBATCH --ntasks=1
#SBATCH --ntasks-per-core=1
#SBATCH --time=00:30:00
#SBATCH --mem=8G
#SBATCH --job-name=mvd-rmse-calc

# Array job sbatch script for RMSE calculation jobs
# Each task processes one initialization
# Submitted by submit_rmse_calc.sh

set -euo pipefail

eval "$(conda shell.bash hook)"
conda activate example_env
cd "$SLURM_SUBMIT_DIR"

calc_script=$1
field=$2
inits_file=$3

# Get the initialization for this array task
init=$(sed -n "${SLURM_ARRAY_TASK_ID}p" "$inits_file")

python "$calc_script" "$field" --init "$init"
