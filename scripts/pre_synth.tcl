# Runs inside the synthesis job directory after relocation. RTL keeps a relative
# assets/ prefix; no user's drive or old build root is embedded in the ROM macro.
set as_source_root [file normalize [file join [file dirname [info script]] ..]]
set as_run_assets [file join [pwd] assets]
file mkdir $as_run_assets
foreach as_rom [glob [file join $as_source_root assets *.hex]] {
    file copy -force $as_rom [file join $as_run_assets [file tail $as_rom]]
}
puts "ALIEN_SANDBOX_PORTABLE_ROMS: [llength [glob [file join $as_run_assets *.hex]]]"
