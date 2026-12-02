# Caller has opened the routed implementation and defined root.
set reports [file join $root build reports native]
set synth_log [file join $root vivado alien_sandbox.runs synth_1 runme.log]
if {[file exists $synth_log]} {
    set sf [open $synth_log r];set synth_text [read $sf];close $sf
    if {[string first {Synth 8-3848} $synth_text]>=0 || [string first {No valid read/write found for RAM} $synth_text]>=0} {
        error "Undriven memory / invalid RAM inference: reject bitstream even when timing and DRC pass"
    }
}
file mkdir $reports
# Keep the hook registered in the portable project as a Utility Source.
set hook [file join $root scripts pre_opt.tcl]
if {[llength [get_files -quiet $hook]]==0} {add_files -fileset utils_1 -norecurse $hook}
foreach path [list [file join $root vivado alien_sandbox.gen sources_1] [file join $root vivado alien_sandbox.ip_user_files]] {
    file mkdir $path
    set keep [open [file join $path .keep] w];puts $keep "Project-local output directory";close $keep
}
report_timing_summary -report_unconstrained -file $reports/timing.rpt
report_utilization -file $reports/utilization.rpt
report_drc -file $reports/drc.rpt
report_route_status -file $reports/route.rpt
report_cdc -details -file $reports/cdc.rpt
report_io -file $reports/io.rpt
report_clocks -file $reports/clocks.rpt
set maxpath [get_timing_paths -delay_type max -max_paths 1]
set minpath [get_timing_paths -delay_type min -max_paths 1]
if {[llength $maxpath]!=1 || [llength $minpath]!=1} {error "Missing timing paths"}
set setup [get_property SLACK $maxpath]
set hold [get_property SLACK $minpath]
set errors 0
set warnings 0
set AS_BRAM_LIMIT 80
set AS_LUT_LIMIT 16000
set AS_DSP_LIMIT 240
if {[file exists [file join $root scripts budget.tcl]]} {source [file join $root scripts budget.tcl]}
set bram_used [expr {[llength [get_cells -hier -filter {REF_NAME == RAMB36E1}]]+0.5*[llength [get_cells -hier -filter {REF_NAME == RAMB18E1}]]}]
set lut_used [llength [get_cells -hier -filter {REF_NAME =~ LUT*}]]
set dsp_used [llength [get_cells -hier -filter {REF_NAME =~ DSP48*}]]
set resource_ok [expr {$bram_used<=$AS_BRAM_LIMIT && $lut_used<=$AS_LUT_LIMIT && $dsp_used<=$AS_DSP_LIMIT}]
set memory [open $reports/memory_cells.csv w]
puts $memory "name,primitive,width_a,width_b"
foreach c [get_cells -hier -filter {REF_NAME == RAMB36E1 || REF_NAME == RAMB18E1}] {
    puts $memory "[get_property NAME $c],[get_property REF_NAME $c],[get_property READ_WIDTH_A $c],[get_property READ_WIDTH_B $c]"
}
close $memory
foreach v [get_drc_violations] {
    set sev [get_property SEVERITY $v]
    if {$sev eq "Warning"} {incr warnings}
    if {$sev eq "Error" || $sev eq "Critical Warning" || [string match "*REQP-1839*" $v]} {incr errors}
}
set f [open $reports/summary.json w]
puts $f "\{\"evidence_level\":\"native_routed\",\"setup_ns\":$setup,\"hold_ns\":$hold,\"serious_drc\":$errors,\"drc_warnings\":$warnings,\"drc_total\":[llength [get_drc_violations]],\"bram_tiles\":$bram_used,\"lut\":$lut_used,\"dsp\":$dsp_used,\"resource_ok\":$resource_ok,\"board_tested\":false\}"
close $f
write_checkpoint -force $reports/alien_sandbox_routed.dcp
if {$setup<0 || $hold<0 || $errors>0 || !$resource_ok} {error "Timing / DRC / resource gate failed; no new bitstream produced"}
file mkdir [file join $root build bitstream]
set version_file [open [file join $root VERSION] r]
set sandbox_version [string trim [read $version_file]]
close $version_file
set bitname "alien_sandbox_v[string map {. {}} $sandbox_version].bit"
write_bitstream -force [file join $root build bitstream $bitname]
puts "ALIEN_SANDBOX_NATIVE_PASS setup=$setup hold=$hold"
