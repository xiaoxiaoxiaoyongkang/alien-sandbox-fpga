"""Observe complete normal-key missions on current RTL; never write internal state."""
from pathlib import Path
import hashlib,json,subprocess,sys,types,importlib
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'build/playtest_v019'
E=WORK/'evidence';E.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=[]
for label,layout in [('A',0),('B',1),('B_fire',1)]:
 child=subprocess.Popen([str(WORK/'obj/Vas_play_top')],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def read():
  while True:
   line=child.stdout.readline()
   if not line:raise RuntimeError('RTL child closed')
   if line.startswith('{'):
    state=json.loads(line);assert 'error' not in state,state;return state
 def op(line):child.stdin.write(line+'\n');child.stdin.flush();return read()
 state=read()
 if layout:state=op('key l')
 fresh=[]
 def call(kind,**kw):
  global state
  req={'op':kind,**kw}
  if kind=='new':assert not fresh and kw.get('layout',0)==layout
  elif kind=='step':state=op(f"step {kw['n']} {kw.get('keys') or '-'}")
  elif kind=='key':state=op('key '+kw['keys'])
  elif kind=='map':state=op('map '+(E/f"record_{label}_{kw['name']}.hex").relative_to(ROOT).as_posix())
  elif kind=='status':state=op('status')
  else:raise AssertionError(req)
  fresh.append({'request':req,'state':state,'origin':'v019 production RTL normal keys only'})
  return state
 try:
  if layout:
   client=types.ModuleType('play_client');client.call=call;client.overview=lambda *args:None;client.WORK=WORK
   sys.modules['play_client']=client
   import route_b
   importlib.reload(route_b)
   sys.argv=['route_b.py']+(['--fire'] if label=='B_fire' else [])
   route_b.main()
  else:
   source=WORK/'input_streams/route_A_v017.jsonl'
   for old in [json.loads(x) for x in source.read_text().splitlines()]:
    req=old['request'];call(req['op'],**{k:v for k,v in req.items() if k!='op'})
  print('ROUTE_END',label,state,flush=True)
  (E/f'route_{label}_latest.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in fresh))
  assert state['mode']==2 and state['bank']==8 and state['ore']==32 and state['deaths']==0,state
  target=E/f'route_{label}_input.jsonl';target.write_text(''.join(json.dumps(x)+'\n' for x in fresh))
  manifest.append({'route':label,'target':target.relative_to(ROOT).as_posix(),'target_sha256':sha(target),'requests':len(fresh)})
  print('FRESH_V019_MISSION_RECORDED',label,len(fresh),flush=True)
 finally:
  child.stdin.write('quit\n');child.stdin.flush();child.wait(timeout=10)
out={'version':'0.19','passed':True,'hardware_opened':False,'input_origin':'A retained normal keys; B adaptive normal-key route, freshly observed','routes':manifest,'source_sha256':{n:sha(ROOT/n) for n in ['verification/playtest_v019/record_missions.py','verification/playtest_v019/route_b.py']}}
(E/'recording_provenance.json').write_text(json.dumps(out,indent=2)+'\n')
