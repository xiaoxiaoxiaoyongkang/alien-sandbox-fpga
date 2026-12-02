"""Normal-key tactical lava kill, real seed and production shared-RAM turn."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];W=ROOT/'build/playtest_v019';E=W/'evidence'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
compiled=json.loads((W/'compiled_manifest.json').read_text());assert all(sha(ROOT/n)==v for n,v in compiled['source_sha256'].items())
child=subprocess.Popen([str(W/'obj/Vas_play_top')],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
trace=[]
def read():
 while True:
  line=child.stdout.readline()
  if not line:raise RuntimeError('RTL closed')
  if line.startswith('{'):
   s=json.loads(line);assert 'error' not in s,s;return s
def op(line):
 child.stdin.write(line+'\n');child.stdin.flush();s=read();trace.append({'input':line,'state':s});return s
try:
 read();op('key l')
 rows=[json.loads(x) for x in (E/'route_B_input.jsonl').read_text().splitlines()]
 for row in rows:
  req=row['request'];kind=req['op']
  if kind=='new':continue
  if kind=='step':s=op(f"step {req['n']} {req.get('keys') or '-'}")
  elif kind=='key':s=op('key '+req['keys'])
  elif kind=='map':s=op('map '+(E/'tactical_route.hex').relative_to(ROOT).as_posix())
  else:s=op('status')
  if s['bank']==4 and s['px']==110 and s['py']==120:break
 else:raise AssertionError('No normal encounter')
 before=s;assert before['alive']==3 and before['kills']==0 and before['energy']==100
 op('key x');op('map '+(E/'tactical_before.hex').relative_to(ROOT).as_posix())
 # Freeze must retain both real actors, then resume with no queued movement.
 op('key p');paused=op('step 120 adwj123456ikf')
 assert paused['mode']==4 and paused['enemy_words']==before['enemy_words'] and paused['health']==before['health']
 op('key p');after=op('step 1 x6fj')
 assert after['mode']==1 and after['tool']==5 and after['kills']==1 and after['alive']==2,after
 assert after['energy']==92 and not(after['enemy_words'][0]&(1<<30)),after
 op('map '+(E/'tactical_after.hex').relative_to(ROOT).as_posix())
 later=op('step 24 x');assert later['kills']==1 and later['mode']==1,later
 path=E/'tactical_lava_input.jsonl';path.write_text(''.join(json.dumps(r)+'\n' for r in trace))
 files=['verification/playtest_v019/enemy_tactical.py','rtl/as_turn.v','rtl/as_enemies.v','rtl/as_game.v','rtl/as_material.v','assets/world.hex','assets/level2.hex']
 report={'version':'0.19','passed':True,'hardware_opened':False,'input_only':True,'before':before,'after':after,'later':later,
         'pause_retains_actors':True,'real_lava_tool_kill':True,'one_stroke_cost':8,'trace':path.relative_to(ROOT).as_posix(),'trace_sha256':sha(path),
         'compiled_binary_sha256':compiled['binary_sha256'],'source_sha256':{**compiled['source_sha256'],**{n:sha(ROOT/n) for n in files}},
         'scope':'Normal reset and actual B starter mining/deposit/encounter. P freezes actors; normal 6/F/J lays real lava and kills a crawler. No internal writes, host sprites or physical-board claim.'}
 (ROOT/'build/reports/enemy_tactical_validation.json').write_text(json.dumps(report,indent=2)+'\n')
 print('INPUT_ONLY_LAVA_KILL_PASS',after,flush=True)
finally:
 child.stdin.write('quit\n');child.stdin.flush();child.wait(timeout=10)
