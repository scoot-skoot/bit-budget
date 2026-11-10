# Scripted C simulation + C synthesis for gemv_fp16 (same settings as the README).
# From the repo root:
#   vitis-run --mode hls --tcl fpga/hls/gemv/fp16/run_hls.tcl
# Reports are copied to results/raw/hls/ (see results/raw/hls/manifest.csv).

set here [file dirname [file normalize [info script]]]
cd $here

open_project -reset proj_gemv_fp16
set_top gemv_fp16
add_files gemv_fp16.cpp
add_files -tb gemv_fp16_tb.cpp
open_solution -reset solution1 -flow_target vivado
set_part xc7z020clg400-1
create_clock -period 10 -name default

csim_design
csynth_design

set rpt proj_gemv_fp16/solution1/syn/report
set raw ../../../../results/raw/hls
file mkdir $raw
file copy -force $rpt/gemv_fp16_csynth.rpt $raw/gemv_fp16_csynth.rpt
file copy -force $rpt/csynth.xml $raw/gemv_fp16_csynth.xml
exit
