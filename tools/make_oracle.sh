#!/bin/bash
# Makes the depthmapX reference outputs for one DXF plan.
# Usage: tools/make_oracle.sh DEPTHMAPXCLI PLAN.dxf GRID FILL_X,FILL_Y OUT_DIR
# Example: tools/make_oracle.sh depthmapXcli gallery.dxf 0.04 3.1,5.6 oracle/gallery_nolinks
# depthmapX is used as a black box: only its command line and its CSV exports.
set -euo pipefail
cli=$1 plan=$2 grid=$3 fill=$4 out=$5
mkdir -p "$out"
"$cli" -f "$plan" -o "$out/plan.graph" -m IMPORT
"$cli" -f "$out/plan.graph" -o "$out/prep.graph" -m VISPREP -pg "$grid" -pp "$fill" -pm
"$cli" -f "$out/prep.graph" -o "$out/vga.graph" -m VGA -vm visibility -vg -vr n
"$cli" -f "$out/vga.graph" -o "$out/data.csv" -m EXPORT -em pointmap-data-csv
"$cli" -f "$out/vga.graph" -o "$out/conn.csv" -m EXPORT -em pointmap-connections-csv
python3 "$(dirname "$0")/convert_depthmapx.py" "$out/data.csv" "$out/conn.csv" "$out/edges.txt" "$out/refs.txt"
