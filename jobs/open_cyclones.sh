#!/usr/bin/env bash

# Kill any existing processes
pkill -f "http.server 8000" 2>/dev/null

module load scitools/default-current

python build_tropical_cyclone_site.py 
python -m http.server 8000 --bind 127.0.0.1 --directory outputs &
firefox http://localhost:8000/html/tropical_cyclones/