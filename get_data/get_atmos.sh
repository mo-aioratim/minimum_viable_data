#!/usr/bin/env bash
# Selective atmospheric data retrieval - direct date iteration approach
# Downloads specific lead times (24-168h) for 0000Z and 1200Z cycles
# Much faster than wildcard queries for large date ranges
# 
# Usage: bash get_atmos.sh <experiment_id>
# Example: bash get_atmos.sh o-aa865
#          bash get_atmos.sh o-aa562

set -euo pipefail

exp_id=${1:-o-aa865}
source="moose:/devfc/$exp_id/field.pp"
destination="/data/scratch/a.ioratimuba/mvd_experiments/$exp_id/atmos_sample_01"

# Lead times to download
lead_times=(24 48 72 96 120 144 168)

# Date ranges: December 2025, January 2026, February 2026
dec_dates=($(seq -w 1 31))
jan_dates=($(seq -w 1 31))
feb_dates=($(seq -w 1 28))

echo "Processing $exp_id"
echo "Lead times: ${lead_times[@]}"
echo ""

# ============================================================================
# December 2025 (year=2025, month=12)
# ============================================================================
echo "=== December 2025 (2025-12) ==="
year=2025
month=12

for date in "${dec_dates[@]}"; do
    # 0000Z cycle: skip December 1 (data starts Dec 2)
    if [[ "$date" != "01" ]]; then
        cycle="0000Z"
        date_time="${year}${month}${date}T${cycle}"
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
    fi
    
    # 1200Z cycle: available for all December dates
    cycle="1200Z"
    date_time="${year}${month}${date}T${cycle}"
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

# ============================================================================
# January 2026 (year=2026, month=01)
# ============================================================================
echo ""
echo "=== January 2026 (2026-01) ==="
year=2026
month=01

for date in "${jan_dates[@]}"; do
    for cycle in "0000Z" "1200Z"; do
        date_time="${year}${month}${date}T${cycle}"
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
done

# ============================================================================
# February 2026 (year=2026, month=02)
# ============================================================================
echo ""
echo "=== February 2026 (2026-02) ==="
year=2026
month=02

for date in "${feb_dates[@]}"; do
    for cycle in "0000Z" "1200Z"; do
        date_time="${year}${month}${date}T${cycle}"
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
done

echo ""
echo "=== Selective download complete for $exp_id ==="
