# Build int4_board.bit + int4_board.hwh for the PYNQ-Z2 from the exported HLS IP.
# Run run_hls.tcl first (it creates proj_int4_board/solution1/impl/ip). Then, from the repo root:
#   vivado -mode batch -source fpga/hls/int4_board/build_bitstream.tcl
# The Vivado project goes in fpga/hls/int4_board/proj_vivado/ (gitignored).
# Outputs: fpga/hls/int4_board/overlay/int4_board.{bit,hwh} (gitignored, copy these to the board).

set here [file dirname [file normalize [info script]]]
cd $here

create_project -force proj_vivado proj_vivado -part xc7z020clg400-1
set_property ip_repo_paths [list proj_int4_board/solution1/impl/ip] [current_project]
update_ip_catalog

create_bd_design int4_board

# Zynq PS, configured by hand (no PYNQ-Z2 board files: the TUL download link is dead).
# PYNQ only reprograms the PL when it loads an overlay; DDR and MIO were already set up
# by the PYNQ boot image, so only the PL-facing settings below matter.
set ps [create_bd_cell -type ip -vlnv xilinx.com:ip:processing_system7 ps7]
set_property -dict [list \
    CONFIG.PCW_CRYSTAL_PERIPHERAL_FREQMHZ {50} \
    CONFIG.PCW_FPGA0_PERIPHERAL_FREQMHZ   {100} \
    CONFIG.PCW_USE_M_AXI_GP0              {1} \
] $ps
apply_bd_automation -rule xilinx.com:bd_rule:processing_system7 \
    -config {make_external "FIXED_IO, DDR" apply_board_preset "0"} $ps

# The HLS decoder; connection automation adds the AXI interconnect + reset block
# and wires s_axi_control to M_AXI_GP0 on FCLK_CLK0.
create_bd_cell -type ip -vlnv xilinx.com:hls:int4_decode:1.0 int4_decode_0
apply_bd_automation -rule xilinx.com:bd_rule:axi4 \
    -config {Master "/ps7/M_AXI_GP0" Clk "Auto"} [get_bd_intf_pins int4_decode_0/s_axi_control]

assign_bd_address
validate_bd_design
save_bd_design

# Keep a re-creatable copy of the block design next to this script (committed).
write_bd_tcl -force int4_board_bd.tcl

make_wrapper -files [get_files int4_board.bd] -top
add_files -norecurse [glob proj_vivado/proj_vivado.gen/sources_1/bd/int4_board/hdl/int4_board_wrapper.v]
set_property top int4_board_wrapper [current_fileset]

launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {
    error "impl_1 did not finish: [get_property STATUS [get_runs impl_1]]"
}

# PYNQ needs the .bit and .hwh with the same base name in the same folder.
file mkdir overlay
file copy -force proj_vivado/proj_vivado.runs/impl_1/int4_board_wrapper.bit overlay/int4_board.bit
file copy -force [glob proj_vivado/proj_vivado.gen/sources_1/bd/int4_board/hw_handoff/int4_board.hwh] overlay/int4_board.hwh

open_run impl_1
report_utilization -file overlay/utilization.rpt
report_timing_summary -file overlay/timing_summary.rpt
exit
