"""Continuous game+material RTL pressure; real seeds, legal input, no pokes."""
from pathlib import Path
import concurrent.futures,hashlib,json,random,subprocess,time
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'build/playtest_v019/pressure_unlocked'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(layout):
 WORK.mkdir(parents=True,exist_ok=True);rng=random.Random(0x5a175000+layout)
 child=subprocess.Popen([str(ROOT/'build/playtest_v019/obj/Vas_play_top')],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def read():
  while True:
   line=child.stdout.readline()
   if not line:raise RuntimeError('RTL child closed')
   if line.startswith('{'):
    state=json.loads(line)
    assert 'error' not in state,state
    return state
 def op(line):
  child.stdin.write(line+'\n');child.stdin.flush();return read()
 state=read()
 if layout:state=op('key l')
 prefix=ROOT/('build/playtest_v019/evidence/route_'+('B' if layout else 'A')+'_input.jsonl')
 for record in [json.loads(x) for x in prefix.read_text().splitlines()][1:]:
  req=record['request'];kind=req['op']
  if kind=='key':state=op('key '+req['keys'])
  elif kind=='step':state=op('step '+str(req['n'])+' '+(req.get('keys') or '-'))
  elif kind=='map':state=op('map build/playtest_v019/pressure_unlocked/setup_'+str(layout)+'.hex')
  elif kind=='status':state=op('status')
  else:raise AssertionError(req)
  if state['bank']==4 and state['relay']:break
 assert state['bank']==4 and state['ore']==16 and state['relay'] and state['deaths']==0,state
 for line in (['step 8 a','key 6f','step 1 j'] if layout else ['step 10 d','key 6f','step 1 j']):state=op(line)
 assert state['tool']==5 and state['energy']==92 and state['mode']==1,state
 initial_commits=state['commits'];initial_actions=state['actions']
 start=time.monotonic();sand=436;checks=0;wins=0;max_deaths=0;last_commits=0;max_physics=0;tools_seen=set();ore_max=16

 seed=[int(x,16)&15 for x in (ROOT/'assets'/('level2.hex' if layout else 'world.hex')).read_text().split()]
 immutable=[i for i,v in enumerate(seed) if v==6]
 trace=WORK/f'layout_{layout}.jsonl'
 try:
  with trace.open('w') as f:
   for i in range(10000):
    keys=rng.choice(['a','a','d','d','w','w','j','j','j','1','2','3','4','5','6','i','k','f','e','x','p','ad','wj','dj','aj'])
    if state['mode']==3:state=op('key re')
    elif state['mode']==2:
     state=op('key re');sand=436;wins+=1
    elif state['mode']==4:state=op('key p')
    elif state['mode']==0:state=op('key e')
    state=op('step 1 '+keys);max_deaths=max(max_deaths,state['deaths']);max_physics=max(max_physics,state['physics_cycles']);tools_seen.add(state['tool']);ore_max=max(ore_max,state['ore'])
    stats=sum(v<<(32*k) for k,v in enumerate(state['stats_words']));drop=(stats>>49)&15
    assert state['bank']+state['fuel']+drop==state['ore']//4,('fuel conservation',layout,i,state)
    assert state['ore']<=32 and state['health']<=100 and state['energy']<=100,state
    f.write(json.dumps({'index':i,'keys':keys,'state':state})+'\n')
    if i%100==99:
     name=f'build/playtest_v019/pressure_unlocked/map_{layout}.hex';state=op('map '+name)
     cells=[int(x,16)&15 for x in (ROOT/name).read_text().split()]
     assert all(cells[k]==6 for k in immutable),('immutable changed',layout,i)
     assert cells.count(2)+state['ore']==32,('ore conservation',layout,i)
     mass=cells.count(3);assert mass>=sand and mass-sand<=1200,('sand mass',layout,i,mass,sand)
     sand=mass;checks+=1
    if i%1000==999:print('UNLOCKED_PRESSURE',layout,i+1,'commits',state['commits'],'deaths',state['deaths'],flush=True)
  result={'layout':layout,'passed':True,'actions':10000,'map_checks':checks,'physics_commits':state['commits']-initial_commits,'setup_actions':initial_actions,'tools_observed':sorted(tools_seen),'max_ore':ore_max,'initial_bank':4,'initial_ore':16,'successful_lava_stroke_before_random':True,'deaths':max_deaths,'wins':wins,'final_sand':sand,'max_physics_cycles':max_physics,'seconds':round(time.monotonic()-start,3),'trace_sha256':sha(trace)}
  (WORK/f'layout_{layout}.json').write_text(json.dumps(result,indent=2)+'\n');return result
 finally:child.stdin.write('quit\n');child.stdin.flush();child.wait(timeout=10)
if __name__=='__main__':
 compiled=json.loads((ROOT/'build/playtest_v019/compiled_manifest.json').read_text())
 assert compiled['passed'] and compiled['version']=='0.19'
 assert sha(ROOT/'build/playtest_v019/obj/Vas_play_top')==compiled['binary_sha256']
 assert all(sha(ROOT/n)==v for n,v in compiled['source_sha256'].items())
 inputs={p.relative_to(ROOT).as_posix():sha(p) for d in ['rtl','assets'] for p in (ROOT/d).rglob('*') if p.is_file() and p.suffix in ['.v','.vh','.hex']}
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(run,[0,1]))
 assert all(sha(ROOT/n)==d for n,d in inputs.items())
 report={'version':'0.19','passed':True,'hardware_opened':False,'actions':20000,'source_sha256':{**inputs,**compiled['source_sha256'],'verification/playtest_v019/unlocked_pressure.py':sha(Path(__file__))},'compiled_binary_sha256':compiled['binary_sha256'],'tests':results,
  'scope':'Two-state compiled production game+world+material RTL, real seed, normal-key BANK4/relay setup plus one successful unlocked lava stroke, input-only continuous updates. No VGA/UART wire/physical thermal proof.'}
 (WORK/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('UNLOCKED_PRESSURE_PASS',report['actions'],flush=True)
