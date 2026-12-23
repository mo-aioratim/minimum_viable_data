#!/usr/bin/env bash

module load scitools/default-current

case=$1

python plot/plot_tropical_cyclone.py --case $case -e o-aa562
python plot/plot_tropical_cyclone.py --case $case -e o-aa864
python plot/plot_tropical_cyclone.py --case $case -e o-aa865
python plot/plot_tropical_cyclone.py --case $case -e o-aa866
python plot/plot_tropical_cyclone.py --case $case -e o-aa867