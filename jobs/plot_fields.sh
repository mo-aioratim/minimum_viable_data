#!/bin/bash -l
#SBATCH --qos=normal
#SBATCH --ntasks=1
#SBATCH --ntasks-per-core=1
#SBATCH --time=02:00:00
#SBATCH --mem=8G
#SBATCH --job-name=mvd-analysis

# Array job sbatch script for parallel analysis
# Each task runs the script for the given experiment
# Submitted by submit_analysis.sh

set -euo pipefail

# conda activate example_env
module load scitools/default-current
cd "$SLURM_SUBMIT_DIR"

script=$1
exp_id=$2

python "$script" -e "$exp_id"
