# Portable entry point. Can create a clean project from the source package.
set root [file normalize [file join [file dirname [info script]] ..]]
if {[llength [get_projects -quiet]]!=0} {error "Close the current project first, or use a new Vivado window"}
if {[file exists [file join $root vivado alien_sandbox.xpr]]} {
    open_project [file join $root vivado alien_sandbox.xpr]
} else {
    set AS_OPEN_INTERACTIVE 1
    set argv [list create]
    source [file join $root scripts create_project.tcl]
    unset AS_OPEN_INTERACTIVE
}
set_property verilog_define [list {ASSET_ROOT="assets/"}] [current_fileset]
set_property include_dirs [list [file join $root rtl]] [current_fileset]
set hook [file join $root scripts pre_opt.tcl]
if {[llength [get_files -quiet $hook]]==0} {add_files -fileset utils_1 -norecurse $hook}
set_property STEPS.OPT_DESIGN.TCL.PRE $hook [get_runs impl_1]
set synth_hook [file join $root scripts pre_synth.tcl]
if {[llength [get_files -quiet $synth_hook]]==0} {add_files -fileset utils_1 -norecurse $synth_hook}
set_property STEPS.SYNTH_DESIGN.TCL.PRE $synth_hook [get_runs synth_1]
update_compile_order -fileset sources_1
puts "ALIEN_SANDBOX_OPENED: $root"
