# Board copy of int4_decode: C simulation, C synthesis, then export as Vivado IP.
# From the repo root:
#   vitis-run --mode hls --tcl fpga/hls/int4_board/run_hls.tcl
# The project goes in fpga/hls/int4_board/proj_int4_board/ (gitignored).
# Reports are NOT copied to results/raw/hls/: the reported cost numbers come from fpga/hls/int4/.

set here [file dirname [file normalize [info script]]]
cd $here

open_project -reset proj_int4_board
set_top int4_decode
add_files int4_decode.cpp
add_files -tb int4_decode_tb.cpp
open_solution -reset solution1 -flow_target vivado
set_part xc7z020clg400-1
create_clock -period 10 -name default

csim_design
csynth_design
export_design -format ip_catalog
exit
