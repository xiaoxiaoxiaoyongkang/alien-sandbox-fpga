# Re-run only implementation after adjusting implementation hooks.
# Reject stale synthesis; changes to RTL/ROM must use the full build instead.
if {![string match "2023.2*" [version -short]]} {error "Vivado 2023.2 required"}
set root [file normalize [file join [file dirname [info script]] ..]]
open_project [file join $root vivado alien_sandbox.xpr]
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {error "Synthesis is incomplete"}
if {[get_property NEEDS_REFRESH [get_runs synth_1]]} {error "Synthesis is stale; use create_project.tcl build"}
set hook [file join $root scripts pre_opt.tcl]
if {[llength [get_files -quiet $hook]]==0} {add_files -fileset utils_1 -norecurse $hook}
set_property STEPS.OPT_DESIGN.TCL.PRE [file join $root scripts pre_opt.tcl] [get_runs impl_1]
reset_run impl_1
launch_runs impl_1 -to_step route_design -jobs 4
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {error "Implementation failed"}
open_run impl_1
source [file join $root scripts report_and_bit.tcl]
close_project
exit 0
