# Scripted C simulation + C synthesis for fp16_mac (FP16 no-decode baseline).
# From the repo root:
#   vitis-run --mode hls --tcl fpga/hls/fp16_mac/run_hls.tcl
# Copies csynth.rpt and csynth.xml next to this file.

set here [file dirname [file normalize [info script]]]
cd $here

open_project -reset proj_fp16_mac
set_top fp16_mac
add_files fp16_mac.cpp
add_files -tb fp16_mac_tb.cpp
open_solution -reset solution1 -flow_target vivado
set_part xc7z020clg400-1
create_clock -period 10 -name default

csim_design
csynth_design

set rpt proj_fp16_mac/solution1/syn/report
file copy -force $rpt/fp16_mac_csynth.rpt csynth.rpt
file copy -force $rpt/csynth.xml csynth.xml
exit
