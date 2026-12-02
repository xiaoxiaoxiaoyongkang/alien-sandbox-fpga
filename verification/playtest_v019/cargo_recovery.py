"""Normal-key cargo acquisition, natural oxygen death, retrieval and deposit."""
from pathlib import Path
import concurrent.futures,hashlib,json,subprocess,time

ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'build/playtest_v019'
OUT=WORK/'evidence/cargo_recovery'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def packed(s):return sum(v<<(32*i) for i,v in enumerate(s['stats_words']))
def check(s):
    assert s['bank']+s['fuel']+((packed(s)>>49)&15)==s['ore']//4,s

def run(layout):
    child=subprocess.Popen([str(WORK/'obj/Vas_play_top')],cwd=ROOT,
                           stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    start=time.monotonic();trace=[]
    def read():
        while True:
            line=child.stdout.readline()
            if not line:raise RuntimeError('RTL process closed')
            if line.startswith('{'):
                s=json.loads(line);assert 'error' not in s,s;check(s);return s
    def op(line):
        child.stdin.write(line+'\n');child.stdin.flush();s=read()
        trace.append({'input':line,'state':s});return s
    try:
        s=read()
        if layout:s=op('key l')
        path=WORK/f"evidence/route_{'B' if layout else 'A'}_input.jsonl"
        for record in [json.loads(x) for x in path.read_text().splitlines()][1:]:
            r=record['request'];kind=r['op']
            if kind=='step':s=op(f"step {r['n']} {r.get('keys') or '-'}")
            elif kind=='key':s=op('key '+r['keys'])
            elif kind=='map':s=op(f'map build/playtest_v019/evidence/cargo_recovery/setup_{layout}.hex')
            elif kind=='status':s=op('status')
            else:raise AssertionError(r)
            if s['ore']==24 and s['fuel']==2:break
        assert s['ore']==24 and s['fuel']==2 and s['bank']==4 and s['mode']==1,s
        carrying=s
        if layout:
            # The new crawler reaches this mine during an oxygen wait. Return
            # with normal keys to CAMP, without E, to isolate oxygen death.
            for _ in range(160):
                if s['px']>=151:break
                s=op('step 1 wd')
            s=op('step 24 x');assert 144<=s['px']<=176 and 74<=s['py']<=100,s
        dead=op('step 3060 x')  # Includes at most 30 ticks of resupply grace.
        assert dead['mode']==3 and dead['cause']==3 and dead['deaths']==1,dead
        assert dead['bank']==4 and dead['ore']==24 and dead['fuel']==0
        assert (packed(dead)>>49)&15==2,dead
        dead=op(f'map build/playtest_v019/evidence/cargo_recovery/dead_{layout}.hex')
        cells=[int(x,16)&15 for x in (OUT/f'dead_{layout}.hex').read_text().split()]
        assert cells.count(2)+dead['ore']==32
        drop_x=(packed(dead)>>32)&511;drop_y=(packed(dead)>>41)&255
        assert cells[(drop_y//2)*160+drop_x//2] not in [5,7],('hazardous cargo marker',dead)
        retry=op('key r');assert retry['mode']==0 and retry['bank']==4 and retry['ore']==24 and retry['deaths']==1
        op('key e')
        if layout:
            s=op('step 1 x')  # Retry is inside the scanned safe CAMP drop.
        else:
            for n,k in [(22,'d'),(25,'x'),(2,'xw'),(32,'d')]:s=op(f'step {n} {k}')
        assert s['fuel']==2 and s['bank']==4 and s['ore']==24 and s['deaths']==1,s
        recovered=op(f'map build/playtest_v019/evidence/cargo_recovery/recovered_{layout}.hex')
        assert (packed(recovered)>>49)&15==0
        for _ in range(160):
            if (s['px']>=151 if layout else s['px']<=156):break
            s=op('step 1 wd' if layout else 'step 1 wa')
        deposited=op('step 24 xe')
        assert deposited['mode']==1 and deposited['bank']==6 and deposited['fuel']==0 and deposited['ore']==24
        assert deposited['deaths']==1 and deposited['health']==100 and deposited['energy']==100
        result={'layout':layout,'passed':True,'carrying':carrying,'dead':dead,'retry':retry,
                'recovered':recovered,'deposited':deposited,'drop_x':drop_x,'drop_y':drop_y,
                'host_seconds':round(time.monotonic()-start,3)}
        p=OUT/f'trace_{layout}.jsonl';p.write_text(''.join(json.dumps(v)+'\n' for v in trace))
        result['trace_sha256']=sha(p)
        (OUT/f'layout_{layout}.json').write_text(json.dumps(result,indent=2)+'\n')
        print('CARGO_RECOVERY_PASS',layout,drop_x,drop_y,flush=True)
        return result
    finally:
        child.stdin.write('quit\n');child.stdin.flush();child.wait(timeout=10)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    compiled=json.loads((WORK/'compiled_manifest.json').read_text())
    inputs={p.relative_to(ROOT).as_posix():sha(p) for d in ['rtl','assets'] for p in (ROOT/d).rglob('*')
            if p.is_file() and p.suffix in ['.v','.vh','.hex']}
    inputs.update(compiled['source_sha256'])
    inputs['verification/playtest_v019/cargo_recovery.py']=sha(Path(__file__))
    for label in ['A','B']:
        p=WORK/f'evidence/route_{label}_input.jsonl';inputs[p.relative_to(ROOT).as_posix()]=sha(p)
    assert sha(WORK/'obj/Vas_play_top')==compiled['binary_sha256']
    assert all(sha(ROOT/n)==v for n,v in inputs.items())
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(run,[0,1]))
    assert all(sha(ROOT/n)==v for n,v in inputs.items())
    report={'version':'0.19','passed':True,'hardware_opened':False,'input_only':True,
            'tests':results,'source_sha256':inputs,
            'scope':'Production game+world+material two-state RTL; legitimate mining, natural oxygen death, retained world, cargo recovery/deposit. No physical or forced-state claim.'}
    (OUT/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print('BOTH_CARGO_RECOVERIES_PASS',flush=True)

if __name__=='__main__':main()
