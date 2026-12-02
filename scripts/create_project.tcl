# Self-contained project creation / implementation. No hardware access.
if {![string match "2023.2*" [version -short]]} {error "Vivado 2023.2 is required"}
set root [file normalize [file join [file dirname [info script]] ..]]
set action [lindex $argv 0]
if {$action eq ""} {set action create}
# Limit top-level scheduling; the v0.8 retry completed with these settings.
set_param general.maxThreads 2
set project_dir [file join $root vivado]
file mkdir $project_dir
create_project alien_sandbox $project_dir -part xc7a100tfgg484-1 -force
foreach path [list [file join $project_dir alien_sandbox.gen sources_1] [file join $project_dir alien_sandbox.ip_user_files]] {
    file mkdir $path
    set keep [open [file join $path .keep] w];puts $keep "Project-local output directory";close $keep
}
set_property target_language Verilog [current_project]
set_property simulator_language Mixed [current_project]
add_files -norecurse [glob [file join $root rtl *.v] [file join $root rtl board *.sv]]
if {[llength [glob -nocomplain [file join $root rtl *.vh]]]>0} {
    add_files -norecurse [glob [file join $root rtl *.vh]]
    set_property file_type {Verilog Header} [get_files *.vh]
}
set_property include_dirs [list [file join $root rtl]] [current_fileset]
set_property verilog_define [list {ASSET_ROOT="assets/"}] [current_fileset]
set_property top as_minisys_top [current_fileset]
add_files -fileset constrs_1 -norecurse [glob [file join $root constraints *.xdc]]
set_property used_in_synthesis false [get_files *03_timing.xdc]
set_property PROCESSING_ORDER LATE [get_files *03_timing.xdc]
add_files -fileset utils_1 -norecurse [file join $root scripts pre_opt.tcl]
add_files -fileset utils_1 -norecurse [file join $root scripts pre_synth.tcl]
set_property STEPS.SYNTH_DESIGN.TCL.PRE [file join $root scripts pre_synth.tcl] [get_runs synth_1]
set_property STEPS.OPT_DESIGN.TCL.PRE [file join $root scripts pre_opt.tcl] [get_runs impl_1]
update_compile_order -fileset sources_1
if {$action eq "build"} {
    launch_runs synth_1 -jobs 2
    wait_on_run synth_1
    if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {error "Synthesis failed"}
    launch_runs impl_1 -to_step route_design -jobs 2
    wait_on_run impl_1
    if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {error "Implementation failed"}
    open_run impl_1
    source [file join $root scripts report_and_bit.tcl]
}
if {![info exists AS_OPEN_INTERACTIVE]} {close_project;exit 0}
