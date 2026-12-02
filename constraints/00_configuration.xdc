# Bank0 / CFGBVS declaration for the scene bring-up bitstream (2026-11-22).
# Same board, same basis and limits as fpga_vga/constraints/00_board_configuration.xdc:
#   1. user XDC declares CFGBVS VCCO / CONFIG_VOLTAGE 3.3 (author-written, not vendor schematic)
#   2. the declaration was proven payload-neutral on the VGA project (byte-identical configured
#      payload with and without it; only the ASCII build-time digits differ)
#   3. 2026-11-22 board test: the VGA bitstream programmed and displayed; bank-15 LVCMOS33 works
# Not evidence: Vivado cannot measure VCCO_0/CFGBVS. Correct these lines from the schematic if
# the board differs; do not lower DRC severity.
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]