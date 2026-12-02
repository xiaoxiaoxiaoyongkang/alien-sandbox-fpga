"""Natural oxygen death and paused/terminal input isolation, no state pokes."""
from pathlib import Path
import hashlib,json,subprocess,time

ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'build/playtest_v019'
EVIDENCE=WORK/'evidence'
FIELDS=['px','py','facing','mode','aim','tool','oxygen','energy','health','ore',
        'fuel','bank','seconds','deaths','cause','relay','evac','evac_seconds','layout']

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    manifest=json.loads((WORK/'compiled_manifest.json').read_text())
    assert all(sha(ROOT/n)==v for n,v in manifest['source_sha256'].items())
    assert sha(WORK/'obj/Vas_play_top')==manifest['binary_sha256']
    child=subprocess.Popen([str(WORK/'obj/Vas_play_top')],cwd=ROOT,
                           stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    trace=[];start=time.monotonic()
    def read():
        while True:
            line=child.stdout.readline()
            if not line:raise RuntimeError('RTL child closed')
            if line.startswith('{'):
                state=json.loads(line);assert 'error' not in state,state
                return state
    def op(line):
        child.stdin.write(line+'\n');child.stdin.flush();state=read()
        trace.append({'input':line,'state':state});return state
    def frozen(before,after):
        assert {k:before[k] for k in FIELDS}=={k:after[k] for k in FIELDS},(before,after)
        assert before['commits']==after['commits']
    try:
        read();op('key e')
        pause=op('key p');assert pause['mode']==4
        before=op('map build/playtest_v019/evidence/pause_before.hex')
        after=op('step 120 adwje123456ikfx')
        frozen(before,after)
        op('map build/playtest_v019/evidence/pause_after.hex')
        assert sha(EVIDENCE/'pause_before.hex')==sha(EVIDENCE/'pause_after.hex')
        op('key r');after=op('key r');assert after['mode']==0
        op('key e');after=op('key p');assert after['mode']==4
        after=op('key p');assert after['mode']==1
        # At a safe base, E is never sent; oxygen expires through real ticks.
        dead=op('step 3000 x')
        assert dead['mode']==3 and dead['oxygen']==0 and dead['cause']==3 and dead['deaths']==1,dead
        before=op('map build/playtest_v019/evidence/failed_before.hex')
        after=op('step 120 adwje123456ikfpx')
        frozen(before,after)
        op('map build/playtest_v019/evidence/failed_after.hex')
        assert sha(EVIDENCE/'failed_before.hex')==sha(EVIDENCE/'failed_after.hex')
        retry=op('key r');assert retry['mode']==0 and retry['deaths']==1
        assert retry['oxygen']==100 and retry['health']==100
        repeated=op('key r');frozen(retry,repeated)
        after=op('key e');assert after['mode']==1 and after['deaths']==1
        result={'version':'0.19','passed':True,'input_only':True,'hardware_opened':False,
                'natural_oxygen_death':True,'pause_and_failed_controls_frozen':True,
                'pause_double_R_new_run':True,'failed_single_R_retains_death_count':True,
                'second_R_on_retry_title_ignored':True,'death_state':dead,'retry_state':retry,
                'host_seconds':round(time.monotonic()-start,3),'source_sha256':{
                    **manifest['source_sha256'],'verification/playtest_v019/terminal_controls.py':sha(Path(__file__))}}
        (EVIDENCE/'terminal_controls_trace.jsonl').write_text(''.join(json.dumps(v)+'\n' for v in trace))
        result['trace_sha256']=sha(EVIDENCE/'terminal_controls_trace.jsonl')
        (EVIDENCE/'terminal_controls.json').write_text(json.dumps(result,indent=2)+'\n')
        print('NATURAL_DEATH_TERMINAL_CONTROLS_PASS',flush=True)
    finally:
        child.stdin.write('quit\n');child.stdin.flush();child.wait(timeout=10)

if __name__=='__main__':main()
