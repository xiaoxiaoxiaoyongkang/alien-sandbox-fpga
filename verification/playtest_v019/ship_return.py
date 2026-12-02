"""Normal-input recovery from the user's mistaken first trip to the ship."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'build/playtest_v019';E=WORK/'evidence'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
compiled=json.loads((WORK/'compiled_manifest.json').read_text())
assert compiled['version']=='0.19' and compiled['passed']
assert sha(WORK/'obj/Vas_play_top')==compiled['binary_sha256']
assert all(sha(ROOT/n)==h for n,h in compiled['source_sha256'].items())
child=subprocess.Popen([str(WORK/'obj/Vas_play_top')],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
trace=[]
def read():
 while True:
  line=child.stdout.readline()
  if not line:raise RuntimeError('RTL child closed')
  if line.startswith('{'):
   s=json.loads(line);assert 'error' not in s,s;return s
def op(line):
 child.stdin.write(line+'\n');child.stdin.flush();s=read();trace.append({'input':line,'state':s});return s
def stage(name,s):print(name,{k:s[k] for k in ['px','py','ore','fuel','bank','oxygen','mode']},flush=True)
def reach(name,keys,predicate,limit=160):
 s=op('status')
 for _ in range(limit):
  if predicate(s):stage(name,s);return s
  s=op('step 1 '+keys);assert s['mode']==1,s
 raise AssertionError((name,s))
try:
 read();op('key l')
 records=[json.loads(x) for x in (E/'route_B_input.jsonl').read_text().splitlines()]
 for row in records[1:]:
  r=row['request']
  if r['op']=='key':s=op('key '+r['keys'])
  elif r['op']=='step':s=op(f"step {r['n']} {r.get('keys') or '-'}")
  else:raise AssertionError(r)
  if s['ore']==16 and s['fuel']==4 and s['bank']==0:break
 assert s['ore']==16 and s['fuel']==4 and s['bank']==0
 stage('starter_full',s)
 reach('camp_deck','d',lambda s:s['px']>=155)
 s=op('step 40 x');stage('camp_deck_settled',s)
 reach('left_shaft','a',lambda s:s['px']<=118)
 s=op('step 60 x');stage('bottom',s);assert s['py']>=172
 s=reach('wrong_ship','d',lambda s:s['px']>=260)
 # Wait naturally to the photographed oxygen reading; never poke resources.
 while s['oxygen']>40:s=op('step 30 x')
 assert s['mode']==1 and s['oxygen']==40
 op('key p');paused=op('step 90 x')
 assert paused['mode']==4 and paused['oxygen']==40
 op('key p')
 s=op('step 1 xe');before=s
 assert s['bank']==0 and s['fuel']==4 and ((sum(v<<(i*32) for i,v in enumerate(s['stats_words']))>>54)&15)==9
 reach('return_left_shaft','a',lambda s:s['px']<=118)
 reach('midlevel','xw',lambda s:s['py']<=94)
 reach('base_ladder','a',lambda s:s['px']<=98)
 reach('ladder_top','xw',lambda s:s['py']<=30)
 reach('base','wa',lambda s:s['px']<=56 and s['py']<=30)
 s=op('step 24 xe');stage('base_deposit',s)
 assert s['mode']==1 and s['bank']==4 and s['fuel']==0 and s['ore']==16
 assert all(s[k]==100 for k in ['oxygen','energy','health'])
 p=E/'ship_return_input.jsonl';p.write_text(''.join(json.dumps(x)+'\n' for x in trace))
 inputs={n:sha(ROOT/n) for n in ['rtl/as_game.v','rtl/as_world.v','rtl/as_material.v','rtl/as_level_geometry.v','assets/world.hex','assets/level2.hex','verification/playtest_v019/ship_return.py']}
 out={'version':'0.19','passed':True,'hardware_opened':False,'input_only':True,'layout':1,'wrong_ship':before,'returned_and_deposited':s,'trace':p.relative_to(ROOT).as_posix(),'trace_sha256':sha(p),'compiled_binary_sha256':compiled['binary_sha256'],'source_sha256':{**compiled['source_sha256'],**inputs},'scope':'Normal reset, real starter mining, first full cargo taken to ship, then returned along left ladders and deposited at base. No internal writes or physical-board claim.'}
 (ROOT/'build/reports/supply_route_validation.json').write_text(json.dumps(out,indent=2)+'\n')
 print('SHIP_TO_BASE_RETURN_PASS',flush=True)
finally:
 child.stdin.write('quit\n');child.stdin.flush();child.wait(timeout=10)
