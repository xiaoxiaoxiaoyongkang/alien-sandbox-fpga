# Vivado opt_design performs BRAM power gating even without a separate
# power_opt_design step. Exclude RAMs to stop reset look-ahead from creating
# async RAM enables (REQP-1839). Do not waive or downgrade the DRC rule.
# AMD UG835 set_power_opt / UG904 opt_design.
set sandbox_brams [get_cells -hier -filter {REF_NAME == RAMB18E1 || REF_NAME == RAMB36E1}]
if {[llength $sandbox_brams]==0} {error "Expected inferred BRAMs before opt_design"}
set_power_opt -exclude_cells $sandbox_brams
puts "ALIEN_SANDBOX_BRAM_POWER_GATING_EXCLUDED: [llength $sandbox_brams] cells"
