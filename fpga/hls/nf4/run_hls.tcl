set here [file dirname [file normalize [info script]]]
cd $here

open_project -reset proj_nf4
set_top nf4_decode

add_files nf4_decode.cpp
add_files -tb nf4_decode_tb.cpp

open_solution -reset solution1 -flow_target vivado

set_part xc7z020clg400-1
create_clock -period 10 -name default

csim_design
csynth_design

set rpt proj_nf4/solution1/syn/report
set raw ../../../results/raw/hls

file mkdir $raw

file copy -force \
    $rpt/nf4_decode_csynth.rpt \
    $raw/nf4_decode_csynth.rpt

file copy -force \
    $rpt/csynth.xml \
    $raw/nf4_decode_csynth.xml

exit