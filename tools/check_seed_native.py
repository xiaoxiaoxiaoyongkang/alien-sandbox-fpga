"""Replay routed seed-selection/initialization paths through AMD UNISIM models.
Restricted probe: actual routed world submodule, driven clock/reset/layout and
quiescent surrounding inputs, 33,280 initialization bus samples. The surrounding
core is not elaborated; no whole-game netlist equivalence or physical-video claim.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True)
 ap.add_argument('--vivado-root',type=Path,default=Path('D:/vivado/2023.2'))
 ap.add_argument('--iverilog',default=shutil.which('iverilog') or 'D:/iverilog/bin/iverilog.exe')
 ap.add_argument('--vvp',default=shutil.which('vvp') or 'D:/iverilog/bin/vvp.exe')
 a=ap.parse_args();stage=a.stage.resolve();vendor=a.vivado_root
 dcp=stage/'build/reports/native/alien_sandbox_routed.dcp';dcp_sha=sha(dcp)
 work=ROOT/'build/reports/seed_native';work.mkdir(parents=True,exist_ok=True)
 # Vivado exports in its ASCII producer tree; recipient replay needs no DCP.
 net=stage/'build/seed_native_netlist.v';tcl=stage/'build/export_seed_native.tcl'
 tcl.write_text('open_checkpoint {%s}\nwrite_verilog -force -mode funcsim {%s}\nexit\n'%(dcp.as_posix(),net.as_posix()),encoding='ascii')
 inputs={n:sha(ROOT/n) for n in ['tools/check_seed_native.py','tools/replay_seed_native.py','tools/fixtures/tb_seed_native.sv','assets/world.hex','assets/level2.hex']}
 staged=json.loads((stage/'build_inputs.json').read_text())
 assert all(staged[n]==inputs[n] for n in ['assets/world.hex','assets/level2.hex'])
 started=time.monotonic()
 def run(cmd,log,timeout):
  with (work/log).open('w',encoding='utf-8') as f:
   subprocess.run([str(x) for x in cmd],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=timeout)
 run([vendor/'bin/vivado.bat','-mode','batch','-source',tcl],'export.log',180)
 (work/'seed_native_netlist.v').write_bytes(net.read_bytes());net=work/'seed_native_netlist.v'
 (work/'tb_seed_native.sv').write_bytes((ROOT/'tools/fixtures/tb_seed_native.sv').read_bytes())
 binary=work/'seed_native.vvp'
 # Relative ASCII bench paths avoid ACP $finish filenames from Windows vvp.
 run([a.iverilog,'-g2012','-y',vendor/'data/verilog/src/unisims','-s','tb_seed_native','-s','glbl','-o',binary.relative_to(ROOT),(work/'tb_seed_native.sv').relative_to(ROOT),net.relative_to(ROOT),vendor/'data/verilog/src/glbl.v'],'compile.log',180)
 run([a.vvp,binary.relative_to(ROOT)],'sim.log',600)
 log=(work/'sim.log').read_text(encoding='utf-8',errors='replace')
 assert 'SEED_NATIVE_PASS cells=33280' in log and 'SEED_NATIVE_LAYOUT_PASS layout=0' in log and 'SEED_NATIVE_LAYOUT_PASS layout=1' in log,log[-2000:]
 assert sha(dcp)==dcp_sha and all(sha(ROOT/n)==d for n,d in inputs.items()),'Native probe inputs changed'
 result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,'cells_checked':33280,
  'routed_dcp_sha256':dcp_sha,'netlist_sha256':sha(net),'source_sha256':inputs,'seconds':round(time.monotonic()-started,3),
  'hardware_opened':False,'scope':__doc__,'driven_signals':['world clock','core reset','layout bit','quiescent external inputs'],
  'surrounding_core_elaborated':False,
  'evidence_level':'Routed netlist / UNISIM functional simulation; seed initialization bus only',
  'netlist_path':net.relative_to(ROOT).as_posix()}
 (ROOT/'build/reports/seed_native_validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print('SEED_NATIVE_PASS',json.dumps(result,indent=2))
if __name__=='__main__':main()
