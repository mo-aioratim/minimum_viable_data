#!/usr/bin/env bash
# Selective atmospheric data retrieval - date range approach
# Downloads specific lead times (24-168h) for 0000Z and 1200Z cycles
# Accepts optional date range parameters for parallel execution
#
# Usage: bash get_atmos_by_date.sh <experiment_id> [start_date] [end_date]
# Examples:
#   bash get_atmos_by_date.sh o-aa865                      # Full range (Dec 2025 - Feb 2026)
#   bash get_atmos_by_date.sh o-aa562 20251227 20251231    # Dec 27-31 only
#   bash get_atmos_by_date.sh o-aa562 20260101 20260131    # January only
#   bash get_atmos_by_date.sh o-aa562 20251201 20260228    # Full range explicit

set -euo pipefail

exp_id=${1:-o-aa865}
start_date=${2:-20251202}  # Default: Dec 2 (skip Dec 1 for 0000Z)
end_date=${3:-20260228}    # Default: Feb 28, 2026

source="moose:/devfc/$exp_id/field.pp"
destination="/data/scratch/a.ioratimuba/mvd_experiments/$exp_id/atmos_sample_01"

# Lead times to download
lead_times=(24 48 72 96 120 144 168)

echo "Processing $exp_id"
echo "Date range: $start_date to $end_date"
echo "Lead times: ${lead_times[@]}"
echo ""

# Convert date string (YYYYMMDD) to seconds since epoch for comparison
date_to_seconds() {
    date -d "${1:0:4}-${1:4:2}-${1:6:2}" +%s
}

# Generate next date (YYYYMMDD format)
next_date() {
    date -d "${1:0:4}-${1:4:2}-${1:6:2} + 1 day" +%Y%m%d
}

start_seconds=$(date_to_seconds "$start_date")
end_seconds=$(date_to_seconds "$end_date")

current_date="$start_date"
current_seconds="$start_seconds"

while [[ $current_seconds -le $end_seconds ]]; do
    year=${current_date:0:4}
    month=${current_date:4:2}
    date=${current_date:6:2}
    
    # Skip December 1 for 0000Z cycle (data starts Dec 2)
    if [[ "$current_date" == "20251201" ]]; then
        # Only run 1200Z for Dec 1
        cycle="1200Z"
        date_time="${current_date}T${cycle}"
        echo "Cycle $cycle, date $date:"
        
        for lead_time in "${lead_times[@]}"; do
            lead_time_padded=$(printf "%03d" "$lead_time")
            filename="${date_time}_glm_t${lead_time_padded}.ff"
            outdir="$destination/$date_time"
            
            if [[ -f "$outdir/$filename" ]]; then
                echo "  skip t$lead_time_padded (already downloaded)"
                continue
            fi
            
            mkdir -p "$outdir"
            echo "  downloading t$lead_time_padded..."
            moo get -v "$source/$filename" "$outdir/" || true
        done
    else
        # Both cycles for all other dates
        for cycle in "0000Z" "1200Z"; do
            date_time="${current_date}T${cycle}"
            echo "Cycle $cycle, date $date:"
            
            for lead_time in "${lead_times[@]}"; do
                lead_time_padded=$(printf "%03d" "$lead_time")
                filename="${date_time}_glm_t${lead_time_padded}.ff"
                outdir="$destination/$date_time"
                
                if [[ -f "$outdir/$filename" ]]; then
                    echo "  skip t$lead_time_padded (already downloaded)"
                    continue
                fi
                
                mkdir -p "$outdir"
                echo "  downloading t$lead_time_padded..."
                moo get -v "$source/$filename" "$outdir/" || true
            done
        done
    fi
    
    # Advance to next date
    current_date=$(next_date "$current_date")
    current_seconds=$(date_to_seconds "$current_date")
done

echo ""
echo "=== Download complete for $exp_id ($start_date to $end_date) ==="
