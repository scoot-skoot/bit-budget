# Scripted C simulation + C synthesis for gemv_int4 (same settings as int4_decode).
# From the repo root:
#   vitis-run --mode hls --tcl fpga/hls/gemv/int4/run_hls.tcl
# The project goes in fpga/hls/gemv/int4/proj_gemv_int4/ (gitignored). The reports
# are copied to results/raw/hls/, where analysis/parse_csynth.py reads them.

set here [file dirname [file normalize [info script]]]
cd $here

open_project -reset proj_gemv_int4
set_top gemv_int4
add_files gemv_int4.cpp
add_files -tb gemv_int4_tb.cpp
open_solution -reset solution1 -flow_target vivado
set_part xc7z020clg400-1
create_clock -period 10 -name default

csim_design
csynth_design

set rpt proj_gemv_int4/solution1/syn/report
set raw ../../../../results/raw/hls
file mkdir $raw
file copy -force $rpt/gemv_int4_csynth.rpt $raw/gemv_int4_csynth.rpt
file copy -force $rpt/csynth.xml $raw/gemv_int4_csynth.xml
exit
