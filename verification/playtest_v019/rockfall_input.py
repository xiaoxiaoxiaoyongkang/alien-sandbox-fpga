"""Observe a player-created, unanchored rock falling on the real A seed."""
from pathlib import Path
import hashlib,json,shlex,subprocess
R=Path(__file__).resolve().parents[2];E=R/'build/playtest_v019/evidence';P=R/'build/physics_v019'
for folder in (E,P,R/'build/reports'):folder.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
child=subprocess.Popen([str(R/'build/playtest_v019/obj/Vas_play_top')],cwd=R,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
trace=[]
def read():
 while True:
  line=child.stdout.readline()
  if not line:raise RuntimeError('RTL closed')
  if line.startswith('{'):
   s=json.loads(line);assert 'error' not in s,s;return s
def op(line):
 child.stdin.write(line+'\n');child.stdin.flush();s=read();trace.append({'input':line,'state':s});return s
def snapshot(name):
 p=E/(name+'.hex');s=op('map '+p.relative_to(R).as_posix());return s,[int(v,16) for v in p.read_text().split()]
try:
 read();op('key e');op('step 9 d');op('key x');before,initial=snapshot('rock_before')
 placed=op('step 1 5ij');_,start=snapshot('rock_placed')
 origins=[i for i,(a,b) in enumerate(zip(initial,start)) if (a&15)==0 and (b&15)==1]
 assert len(origins)>=3 and all(start[i]>>4!=15 for i in origins),(placed,origins)
 assert placed['energy']==96 and placed['bank']==0
 rows=[];first=None
 for n in range(1,121):
  s=op('step 1 x')
  if n%2:continue
  _,cells=snapshot('rock_step')
  new=[i for i,(a,b) in enumerate(zip(initial,cells)) if (a&15)==0 and (b&15)==1]
  assert len(new)==len(origins) and sum((v&15)==2 for v in cells)==32
  moved=any(i not in origins for i in new)
  if moved and first is None:first=n
  rows.append({'updates':n,'new_rock_cells':new})
 assert first is not None and max(i//160 for i in new)>max(i//160 for i in origins),(first,rows[-1])
 final,_=snapshot('rock_settled');assert final['health']==100 and final['mode']==1
 t=E/'rockfall_input.jsonl';t.write_text(''.join(json.dumps(r)+'\n' for r in trace))
 commands=P/'rock_core_commands.txt';commands.write_text('0 e\n'+''.join(f'{i} d\n' for i in range(9))+'9 x5ij\n')
 report={'version':'0.19','passed':True,'input_only':True,'hardware_opened':False,'placed':placed,'settled':final,'first_fall_update':first,'created_cells':len(origins),'origins':origins,'observations':rows,'trace_sha256':sha(t),'source_sha256':{n:sha(R/n) for n in ['verification/playtest_v019/rockfall_input.py','rtl/as_game.v','rtl/as_world.v','rtl/as_material.v','rtl/as_enemies.v','rtl/as_turn.v','assets/world.hex']},'scope':'Normal E/D/5/I/J inputs on real A seed, finite unanchored player stone and conserved fall; no internal writes or physical-board claim.'}
 (R/'build/reports/rockfall_input_validation.json').write_text(json.dumps(report,indent=2)+'\n')
 warm=max(0,(10+first)*2-16)
 (P/'capture_rock.sh').write_text('set -e\ncd '+shlex.quote(str(R))+'\nbuild/physics_v019/core_obj/Vas_core '+str(warm)+' 64 0 build/physics_v019/capture_rockfall build/physics_v019/rock_core_commands.txt\n',newline='\n')
 print('INPUT_ONLY_ROCKFALL_PASS',first,len(origins),'capture_warm',warm,flush=True)
finally:
 child.stdin.write('quit\n');child.stdin.flush();child.wait(timeout=10)
