"""Verify the routed buzzer pin and its sequencer driver. No hardware access."""
from pathlib import Path
import argparse,hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--vivado',default='D:/vivado/2023.2/bin/vivado.bat');args=parser.parse_args()
    stage=args.stage.resolve();dcp=stage/'build/reports/native/alien_sandbox_routed.dcp'
    script=stage/'build/check_audio.tcl';dump=stage/'build/audio_pin.txt'
    script.write_text('''open_checkpoint {%s}
set p [get_ports buzzer]
if {[llength $p]!=1} {error "Missing buzzer port"}
set pin [get_property PACKAGE_PIN $p]
if {$pin ne "A19" || [get_property IOSTANDARD $p] ne "LVCMOS33"} {error "Buzzer pin/electrical mismatch"}
set bank [get_property BANK [get_package_pins $pin]]
if {$bank ne "16" || [get_property DRIVE $p] ne "4" || [get_property SLEW $p] ne "SLOW"} {error "Buzzer bank/drive mismatch"}
set starts [get_property NAME [all_fanin -flat -startpoints_only -to $p]]
set regs [get_cells -hier -filter {NAME =~ *audio*buzzer_reg* && REF_NAME =~ FD*}]
if {[llength $regs]!=1} {error "Expected one audio waveform register"}
set q [get_pins -of_objects $regs -filter {REF_PIN_NAME == Q}]
set endpoints [get_property NAME [all_fanout -flat -endpoints_only -from $q]]
set connected 0
foreach endpoint $endpoints {if {$endpoint eq "buzzer"} {set connected 1}}
if {!$connected} {error "Audio register Q does not reach buzzer port: $endpoints"}
set f [open {%s} w]
puts $f $pin
puts $f $bank
puts $f [get_property IOSTANDARD $p]
puts $f [get_property DRIVE $p]
puts $f [get_property SLEW $p]
puts $f $starts
puts $f [get_property NAME $q]
puts $f $endpoints
close $f
exit
'''%(dcp.as_posix(),dump.as_posix()),encoding='ascii')
    reports=ROOT/'build/reports'
    with (reports/'audio_impl.log').open('w',encoding='utf-8') as stream:
        subprocess.run([args.vivado,'-mode','batch','-source',str(script)],cwd=stage,stdout=stream,stderr=subprocess.STDOUT,check=True)
    lines=dump.read_text().splitlines()
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,
        'pin':lines[0],'bank':int(lines[1]),'iostandard':lines[2],'drive_ma':int(lines[3]),'slew':lines[4],
        'sequencer_connected':True,'fanin_startpoints':lines[5],'driver_q_pin':lines[6],'fanout_endpoints':lines[7], 'routed_dcp_sha256':sha(dcp),
        'hardware_opened':False,'physical_audibility_verified':False,
        'scope':'Routed pin/standard/driver connectivity; no analog voltage, loudness or speaker test',
        'source_sha256':{n:sha(ROOT/n) for n in ['rtl/as_audio.v','rtl/as_sound_events.v','rtl/as_core.v','rtl/as_minisys_top.v','constraints/04_audio.xdc','tools/check_audio_impl.py']}}
    (reports/'audio_impl_validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(result);print('AUDIO_IMPL_PASS')
if __name__=='__main__':main()
