"""Input-only production turn/world idle occupancy evidence; no state writes."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/physics_v019/idle_v019';OUT.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs={p.relative_to(ROOT).as_posix():sha(p) for d in ['rtl','assets'] for p in (ROOT/d).rglob('*') if p.suffix in ('.v','.vh','.hex')}
results=[]
for level in (0,1):
 child=subprocess.Popen([str(ROOT/'build/playtest_v019/obj/Vas_play_top')],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def read():
  while True:
   line=child.stdout.readline()
   if not line:raise RuntimeError('RTL process closed')
   if line.startswith('{'):
    s=json.loads(line);assert 'error' not in s,s;return s
 def op(line):child.stdin.write(line+'\n');child.stdin.flush();return read()
 read()
 if level:op('key l')
 op('key e');previous=None;records=[];stable=0;initial=None
 try:
  for n in range(0,1601,4):
   if n:op('step 4 -')
   if n%120==0:op('key e') # Normal base refill prevents oxygen expiry.
   p=OUT/f"{'B' if level else 'A'}_{n:04d}.hex"
   s=op('map '+p.relative_to(ROOT).as_posix());assert s['mode']==1 and s['bank']==0 and s['health']==100,s
   cells=[int(x,16)&15 for x in p.read_text().split()]
   counts={str(k):cells.count(k) for k in [0,1,2,3,4,5,6,7,8,9]}
   if initial is None:initial=counts
   # Every quench consumes one water + one lava and creates one rock.
   reaction=initial['4']-counts['4']
   assert reaction>=0 and initial['5']-counts['5']==reaction and counts['1']-initial['1']==reaction
   assert counts['3']==initial['3'] and counts['2']==32 and counts['6']==initial['6'],counts
   changes={str(k):0 if previous is None else sum((a==k)!=(b==k) for a,b in zip(previous,cells)) for k in [1,3,4,5]}
   stable=stable+4 if previous is not None and not any(changes.values()) else 0
   records.append({'updates':n,'changed_since_four_updates':changes,'counts':counts,'state':s,'snapshot':p.relative_to(ROOT).as_posix(),'sha256':sha(p)})
   previous=cells
  assert stable>=128,('real seed did not stabilize',level,stable,records[-5:])
  results.append({'layout':level,'updates':1600,'stable_updates':stable,'records':records})
  print('REAL_SEED_IDLE_PASS',level,'updates=1600 stable='+str(stable),flush=True)
 finally:
  child.stdin.write('quit\n');child.stdin.flush();child.wait(timeout=10)
assert all(sha(ROOT/n)==v for n,v in inputs.items())
report={'version':'0.19','passed':True,'hardware_opened':False,'input_only':True,'maps':results,'source_sha256':inputs,
        'scope':'Actual production turn/material/world RTL, both seeds, 1600 idle updates each with normal E refills; occupancy and reactions checked separately from animated color.'}
(ROOT/'build/reports/physics_idle_validation.json').write_text(json.dumps(report,indent=2)+'\n')
