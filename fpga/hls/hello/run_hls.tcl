# Scripted C simulation + C synthesis for vector_add (HLS hello world).
# From the repo root:
#   vitis-run --mode hls --tcl fpga/hls/hello/run_hls.tcl
# Copies csynth.rpt and csynth.xml next to this file.

set here [file dirname [file normalize [info script]]]
cd $here

open_project -reset proj_hello
set_top vector_add
add_files vector_add.cpp
add_files -tb vector_add_tb.cpp
open_solution -reset solution1 -flow_target vivado
set_part xc7z020clg400-1
create_clock -period 10 -name default

csim_design
csynth_design

set rpt proj_hello/solution1/syn/report
file copy -force $rpt/vector_add_csynth.rpt csynth.rpt
file copy -force $rpt/csynth.xml csynth.xml
exit
