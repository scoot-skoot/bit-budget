# Scripted C simulation + C synthesis for mxfp4_decode.
# From the repo root:
# vitis-run --mode hls --tcl fpga/hls/mxfp4/run_hls.tcl

set here [file dirname [file normalize [info script]]]
cd $here

open_project -reset proj_mxfp4
set_top mxfp4_decode

add_files mxfp4_decode.cpp
add_files -tb mxfp4_decode_tb.cpp

open_solution -reset solution1 -flow_target vivado
set_part xc7z020clg400-1
create_clock -period 10 -name default

csim_design
csynth_design

set rpt proj_mxfp4/solution1/syn/report
set raw ../../../results/raw/hls

file mkdir $raw

file copy -force \
    $rpt/mxfp4_decode_csynth.rpt \
    $raw/mxfp4_decode_csynth.rpt

file copy -force \
    $rpt/csynth.xml \
    $raw/mxfp4_decode_csynth.xml

exit