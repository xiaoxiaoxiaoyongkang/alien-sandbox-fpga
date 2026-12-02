"""Recipient replay of the routed seed-initialization probe. No hardware access."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--vivado-root',type=Path,default=Path('D:/vivado/2023.2'))
 ap.add_argument('--iverilog',default=shutil.which('iverilog') or 'D:/iverilog/bin/iverilog.exe')
 ap.add_argument('--vvp',default=shutil.which('vvp') or 'D:/iverilog/bin/vvp.exe');a=ap.parse_args()
 meta=json.loads((ROOT/'build/reports/seed_native_validation.json').read_text())
 net=ROOT/meta['netlist_path'];assert meta['passed'] and sha(net)==meta['netlist_sha256']
 for n,d in meta['source_sha256'].items():assert sha(ROOT/n)==d,n
 work=ROOT/'build/local_checks/seed_native';work.mkdir(parents=True,exist_ok=True)
 binary=work/'seed_native.vvp';start=time.monotonic()
 def run(cmd,name,timeout):
  with (work/name).open('w',encoding='utf-8') as f:subprocess.run([str(v) for v in cmd],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=timeout)
 run([a.iverilog,'-g2012','-y',a.vivado_root/'data/verilog/src/unisims','-s','tb_seed_native','-s','glbl','-o',binary.relative_to(ROOT),'tools/fixtures/tb_seed_native.sv',net.relative_to(ROOT),a.vivado_root/'data/verilog/src/glbl.v'],'compile.log',180)
 run([a.vvp,binary.relative_to(ROOT)],'sim.log',600)
 log=(work/'sim.log').read_text(encoding='utf-8',errors='replace');assert 'SEED_NATIVE_PASS cells=33280' in log
 result={'version':meta['version'],'passed':True,'cells_checked':33280,'netlist_sha256':sha(net),'hardware_opened':False,
  'scope':'Recipient replay of routed world initialization bus with driven controls/quiescent external inputs; no resynthesis or whole-SoC/physical claim',
  'seconds':round(time.monotonic()-start,3)}
 (work/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print('SEED_NATIVE_RECIPIENT_PASS',result)
if __name__=='__main__':main()
