"""Clean same-machine rebuild after moving the XPR and source/ROM tree.
No runs/cache/checkpoints are copied. No serial/JTAG operation is performed.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,time
ROOT=Path(__file__).resolve().parents[1]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inputs(root):return {p.relative_to(root).as_posix():sha(p) for folder in ['rtl','assets','constraints'] for p in sorted((root/folder).rglob('*')) if p.is_file() and p.suffix in ('.v','.sv','.vh','.hex','.xdc')}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--probe',type=Path,required=True)
    ap.add_argument('--vivado',default='D:/vivado/2023.2/bin/vivado.bat');a=ap.parse_args()
    source=a.source.resolve();probe=a.probe.resolve();marker=probe/'.alien_sandbox_relocation'
    if not str(probe).isascii() or probe==source or source in probe.parents:raise SystemExit('Use a separate ASCII probe directory')
    if probe.exists() and any(probe.iterdir()) and not marker.exists():raise SystemExit('Unrelated probe directory')
    probe.mkdir(parents=True,exist_ok=True);marker.write_text(source.as_posix())
    if (probe/'vivado/alien_sandbox.runs').exists():raise SystemExit('Use a fresh probe; previous runs would weaken this check')
    for folder in ['rtl','assets','constraints','scripts']:shutil.copytree(source/folder,probe/folder,dirs_exist_ok=True)
    for name in ['VERSION','project.json']:shutil.copy2(source/name,probe/name)
    (probe/'vivado').mkdir(exist_ok=True);shutil.copy2(source/'vivado/alien_sandbox.xpr',probe/'vivado/alien_sandbox.xpr')
    before=inputs(source);assert before==inputs(probe)
    script='''set root [file normalize [file dirname [info script]]]
set_param general.maxThreads 2
open_project [file join $root vivado alien_sandbox.xpr]
set rom_macro [get_property verilog_define [current_fileset]]
set rom_clean [string map [list [format %c 92] {}] $rom_macro]
if {$rom_clean ne {ASSET_ROOT="assets/"}} {error "ROM macro is not portable: $rom_macro"}
foreach f [get_files -all] {
 set path [file normalize [get_property NAME $f]]
 if {![string equal -nocase [string range $path 0 [expr {[string length $root]-1}]] $root]} {error "Source escaped relocated root: $path"}
}
reset_run synth_1
launch_runs synth_1 -jobs 2
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {error "Relocated synthesis failed"}
launch_runs impl_1 -to_step route_design -jobs 2
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {error "Relocated implementation failed"}
open_run impl_1
source [file join $root scripts report_and_bit.tcl]
close_project
exit
'''
    (probe/'verify_relocation.tcl').write_text(script,encoding='ascii');start=time.monotonic()
    report=ROOT/'build/reports'
    with (report/'relocation_build.log').open('w',encoding='utf-8') as log:
        subprocess.run([a.vivado,'-mode','batch','-source','verify_relocation.tcl'],cwd=probe,stdout=log,stderr=subprocess.STDOUT,check=True)
    native=json.loads((probe/'build/reports/native/summary.json').read_text());tag='v'+(source/'VERSION').read_text().strip().replace('.','')
    rel='build/bitstream/alien_sandbox_'+tag+'.bit';original=(source/rel).read_bytes();rebuilt=(probe/rel).read_bytes()
    sync=b'\xaa\x99\x55\x66'
    def payload(data):return hashlib.sha256(data[data.index(sync):]).hexdigest()
    result={'version':(source/'VERSION').read_text().strip(),'passed':native['setup_ns']>=0 and native['hold_ns']>=0 and not native['serious_drc'] and bool(native['resource_ok']),
            'scope':'Same machine, different root; copied XPR opened directly, clean synthesis/place/route; not third-party or physical evidence',
            'copied_run_or_checkpoint':False,'relative_asset_root':True,'source_inputs_sha256':before,
            'source_still_matches':before==inputs(source)==inputs(probe),'native':native,'seconds':round(time.monotonic()-start,2),
            'primary_bit_payload_sha256':payload(original),'rebuilt_bit_payload_sha256':payload(rebuilt),
            'bit_payload_identical':payload(original)==payload(rebuilt),'board_tested':False}
    result['passed'] &= result['source_still_matches']
    (report/'relocation_validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
