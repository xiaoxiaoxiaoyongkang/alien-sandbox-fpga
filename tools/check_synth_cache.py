"""Validate the synthesized row cache with real UNISIM primitives.

Pure RTL missed a Vivado 2023.2 function/array read mismatch in v0.6.
This check uses a project synthesis run (not in-process synth_design), then
runs the independent two-frame neighbourhood scoreboard on that netlist.
No serial, JTAG, or physical board is opened.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,time

ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser()
    tag='v'+json.loads((ROOT/'project.json').read_text())['version'].replace('.','')
    ap.add_argument('--stage',type=Path,default=ROOT/'build/synth_cache_work' if str(ROOT).isascii() else None)
    ap.add_argument('--vivado-root',type=Path,default=Path('D:/vivado/2023.2'))
    args=ap.parse_args()
    if args.stage is None:ap.error("Non-ASCII source path: pass an ASCII --stage for the cache probe")
    stage=args.stage.resolve();vendor=args.vivado_root
    if not str(stage).isascii():raise SystemExit('Choose an ASCII synthesis-check path')
    marker=stage/'.alien_sandbox_synth_check'
    if stage.exists() and any(stage.iterdir()) and not marker.exists():raise SystemExit('Not an owned check directory')
    stage.mkdir(parents=True,exist_ok=True);marker.write_text(str(ROOT),encoding='utf-8')
    files=['rtl/as_scene_cache.v','rtl/as_config.vh','rtl/as_video_timing.v','tests/tb_scene_cache.sv']
    before={n:sha(ROOT/n) for n in files}
    for n in files:
        (stage/n).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/n,stage/n)
    script='''create_project cache_probe {%s/project} -part xc7a100tfgg484-1 -force
set_property include_dirs {%s/rtl} [current_fileset]
add_files {%s/rtl/as_scene_cache.v}
set_property top as_scene_cache [current_fileset]
set_property STEPS.SYNTH_DESIGN.ARGS.FLATTEN_HIERARCHY none [get_runs synth_1]
launch_runs synth_1 -jobs 2
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] ne "100%%"} {error "Cache synthesis failed"}
open_run synth_1
write_verilog -force -mode funcsim {%s/cache_netlist.v}
report_utilization -file {%s/cache_utilization.rpt}
exit
'''%tuple([stage.as_posix()]*5)
    (stage/'synth.tcl').write_text(script,encoding='ascii')
    report=ROOT/'build/reports';report.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    def run(cmd,log):
        with (report/log).open('w',encoding='utf-8') as f:
            result=subprocess.run([str(v) for v in cmd],cwd=stage,stdout=f,stderr=subprocess.STDOUT)
        return result.returncode
    synth_log='synth_cache_build.log'
    rc=run([vendor/'bin/vivado.bat','-mode','batch','-source',stage/'synth.tcl'],synth_log)
    if rc:raise SystemExit('Cache synthesis failed; see '+str(report/synth_log))
    native=(stage/'project/cache_probe.runs/synth_1/runme.log').read_text(errors='replace')
    if 'does not have driver' in native or 'No valid read/write found for RAM' in native:
        raise SystemExit('Undriven/invalid cache RAM inference remains')
    cmd=['D:/iverilog/bin/iverilog.exe','-g2012','-y',vendor/'data/verilog/src/unisims',
         '-s','tb_scene_cache','-s','glbl','-o','cache.vvp',stage/'tests/tb_scene_cache.sv',
         stage/'rtl/as_video_timing.v',stage/'cache_netlist.v',vendor/'data/verilog/src/glbl.v']
    rc=run(cmd,'synth_cache_compile.log')
    if rc:raise SystemExit('Netlist simulation compilation failed')
    rc=run(['D:/iverilog/bin/vvp.exe','cache.vvp'],'synth_cache_sim.log')
    output=(report/'synth_cache_sim.log').read_text()
    passed=rc==0 and 'SCENE_CACHE_PASS pixels=532480' in output
    if before!={n:sha(ROOT/n) for n in files}:passed=False
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],
            'passed':passed,'evidence_level':'Vivado synthesized netlist / UNISIM functional simulation',
            'pixels_checked':532480 if passed else 0,'source_sha256':before,
            'netlist_sha256':sha(stage/'cache_netlist.v'),'seconds':round(time.monotonic()-started,2),
            'board_tested':False}
    (report/'synth_cache').mkdir(exist_ok=True)
    shutil.copy2(stage/'cache_netlist.v',report/'synth_cache/cache_netlist.v')
    result['netlist_path']='build/reports/synth_cache/cache_netlist.v'
    (report/'synth_cache_validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2));print('SYNTH_CACHE_'+('PASS' if passed else 'FAIL'))
    return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
