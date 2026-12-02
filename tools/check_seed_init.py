"""Compare both routed world-ROM initializations with all 33,280 source cells."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);a=ap.parse_args()
 stage=a.stage.resolve();dcp=stage/'build/reports/native/alien_sandbox_routed.dcp'
 dump=stage/'build/seed_init.txt';script=stage/'build/seed_init.tcl'
 script.write_text('''open_checkpoint {%s}
set f [open {%s} w]
foreach c [lsort [get_cells -hier -filter {NAME =~ *seed*storage* && REF_NAME =~ RAMB*}]] {
 puts $f "CELL\t[get_property NAME $c]\t[get_property REF_NAME $c]\t[get_property READ_WIDTH_A $c]\t[get_property READ_WIDTH_B $c]"
 set count [expr {[get_property REF_NAME $c] eq "RAMB36E1" ? 128 : 64}]
 for {set i 0} {$i<$count} {incr i} {puts $f [get_property [format INIT_%%02X $i] $c]}
}
close $f
exit
'''%(dcp.as_posix(),dump.as_posix()),encoding='ascii')
 reports=ROOT/'build/reports'
 with (reports/'seed_init.log').open('w',encoding='utf-8') as log:
  subprocess.run(['D:/vivado/2023.2/bin/vivado.bat','-mode','batch','-source',str(script)],cwd=stage,stdout=log,stderr=subprocess.STDOUT,check=True)
 banks={};key=None
 for line in dump.read_text().splitlines():
  if line.startswith('CELL\t'):
   _,name,primitive,wa,wb=line.split('\t');m=re.search(r'(seed2?_storage)/banks\[(\d+)\]',name);assert m,name
   key=(m[1],int(m[2]));assert key not in banks
   assert wa==wb and int(wa) in (9,18,36,72),(name,wa,wb)
   banks[key]={'stride':int(wa)*8//9,'bits':[]}
  else:
   value=int(line.lower().split("'h")[-1],16);banks[key]['bits'].extend((value>>i)&1 for i in range(256))
 logical={(s,b) for s in ('seed_storage','seed2_storage') for b in range(5)}
 aliases={}
 missing=logical-set(banks)
 # Vivado may share the identical 256-byte final bank. Never accept a missing
 # distinct bank, or infer sharing from a mere matching primitive count.
 assert set(banks)<=logical and len(banks) in (9,10),set(banks)
 if missing:
  assert len(missing)==1 and next(iter(missing))[1]==4,missing
  key=next(iter(missing));other=('seed2_storage' if key[0]=='seed_storage' else 'seed_storage',4)
  assert other in banks
  a_bytes=(ROOT/'assets/world_04.hex').read_text().split()
  b_bytes=(ROOT/'assets/level2_04.hex').read_text().split()
  assert a_bytes==b_bytes,'A missing nonidentical ROM tail is not sharing'
  aliases[key]=other
 checked=0
 for storage,file in [('seed_storage','world.hex'),('seed2_storage','level2.hex')]:
  expected=[int(v,16) for v in (ROOT/'assets'/file).read_text().split()]
  for i,value in enumerate(expected):
   key=(storage,i//4096);bank=banks[aliases.get(key,key)];offset=(i%4096)*bank['stride']
   got=sum(bit<<j for j,bit in enumerate(bank['bits'][offset:offset+8]))
   assert got==value,(storage,i,hex(got),hex(value),bank['stride']);checked+=1
 result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,'cells_checked':checked,
  'physical_rom_banks':len(banks),'logical_rom_banks':10,
  'shared_identical_banks':{f'{a[0]}/{a[1]}':f'{b[0]}/{b[1]}' for a,b in aliases.items()},
  'routed_dcp_sha256':sha(dcp),'physical_verified':False,'source_sha256':{n:sha(ROOT/n) for n in
   ['tools/check_seed_init.py','rtl/as_world.v','rtl/as_banked_memory.v','assets/world.hex','assets/level2.hex']},
  'scope':'Every source byte compared with native RAM primitive INIT; not whole-SoC equivalence or a physical board test'}
 (reports/'seed_init_validation.json').write_text(json.dumps(result,indent=2)+'\n');print('SEED_INIT_PASS',checked)
if __name__=='__main__':main()
