# Scripted C simulation + C synthesis for int4_decode (same settings as the README).
# From the repo root:
#   vitis-run --mode hls --tcl fpga/hls/int4/run_hls.tcl
# The project goes in fpga/hls/int4/proj_int4/ (gitignored). The reports are copied to
# results/raw/hls/, where analysis/parse_csynth.py reads them (see results/raw/hls/manifest.csv).

set here [file dirname [file normalize [info script]]]
cd $here

open_project -reset proj_int4
set_top int4_decode
add_files int4_decode.cpp
add_files -tb int4_decode_tb.cpp
open_solution -reset solution1 -flow_target vivado
set_part xc7z020clg400-1
create_clock -period 10 -name default

csim_design
csynth_design

set rpt proj_int4/solution1/syn/report
set raw ../../../results/raw/hls
file mkdir $raw
file copy -force $rpt/int4_decode_csynth.rpt $raw/int4_decode_csynth.rpt
file copy -force $rpt/csynth.xml $raw/int4_decode_csynth.xml
exit
