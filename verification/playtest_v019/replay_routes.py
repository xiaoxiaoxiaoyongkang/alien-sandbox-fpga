"""Replay observed legal-input missions against the current seed/production RTL.

Run with Linux Python after build.py. No internal state or RAM is writable here.
The read-only map request advances clocks exactly as in the original scout.
"""
from pathlib import Path
import hashlib, json, subprocess, time

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'build/playtest_v019'
EVIDENCE = WORK / 'evidence'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(child):
    while True:
        line = child.stdout.readline()
        if not line:
            raise RuntimeError('RTL process closed before status')
        if line.startswith('{'):
            value = json.loads(line)
            assert 'error' not in value, value
            return value

def run(layout, label):
    trace_path = EVIDENCE / f'route_{label}_input.jsonl'
    trace = [json.loads(x) for x in trace_path.read_text().splitlines()]
    child = subprocess.Popen([str(WORK/'obj/Vas_play_top')], cwd=ROOT,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    started = time.monotonic()
    snapshots = []
    def op(line):
        child.stdin.write(line+'\n'); child.stdin.flush()
        return read(child)
    state = read(child)
    if layout:
        state = op('key l')
    try:
        for i, record in enumerate(trace):
            req = record['request']
            if req['op'] == 'new':
                assert i == 0
            elif req['op'] == 'map':
                path = EVIDENCE / f"replay_{label}_{req['name']}.hex"
                state = op('map '+path.relative_to(ROOT).as_posix())
                snapshots.append({'path':path.relative_to(ROOT).as_posix(), 'sha256':sha(path)})
            elif req['op'] == 'step':
                state = op(f"step {req['n']} {req.get('keys') or '-'}")
            elif req['op'] == 'key':
                state = op('key '+req['keys'])
            elif req['op'] == 'status':
                state = op('status')
            else:
                raise AssertionError(req)
            assert state == record['state'], ('trace diverged', label, i, req,
                                              state, record['state'])
        assert state['mode'] == 2 and state['bank'] == 8 and state['ore'] == 32
        assert state['deaths'] == 0
        won = state
        before_path = EVIDENCE / f'won_{label}_before.hex'
        after_path = EVIDENCE / f'won_{label}_after.hex'
        before = op('map '+before_path.relative_to(ROOT).as_posix())
        after = op('step 120 adwje123456ikfpx')
        fields = ['px','py','facing','mode','aim','tool','oxygen','energy','health',
                  'ore','fuel','bank','seconds','deaths','cause','relay','evac',
                  'evac_seconds','layout','commits']
        assert {k:before[k] for k in fields} == {k:after[k] for k in fields}
        op('map '+after_path.relative_to(ROOT).as_posix())
        assert sha(before_path) == sha(after_path)
        assert op('key r')['mode'] == 0
        assert op('key e')['mode'] == 1
        result = {'layout':layout, 'passed':True, 'requests':len(trace),
                  'input_trace_sha256':sha(trace_path), 'state':won,
                  'won_controls_frozen':True, 'won_single_R_restarts':True,
                  'won_before_sha256':sha(before_path), 'won_after_sha256':sha(after_path),
                  'snapshots':snapshots, 'host_seconds':round(time.monotonic()-started,3)}
        (EVIDENCE/f'route_{label}_replay.json').write_text(json.dumps(result,indent=2)+'\n')
        print('MISSION_REPLAY_PASS',label,len(trace),won['ticks'],flush=True)
        return result
    finally:
        child.stdin.write('quit\n');child.stdin.flush();child.wait(timeout=10)

def main():
    compiled = json.loads((WORK/'compiled_manifest.json').read_text())
    assert compiled['version'] == '0.19' and compiled['passed']
    assert sha(WORK/'obj/Vas_play_top') == compiled['binary_sha256']
    inputs = {p.relative_to(ROOT).as_posix():sha(p) for d in ['rtl','assets']
              for p in (ROOT/d).rglob('*') if p.is_file() and p.suffix in ['.v','.vh','.hex']}
    inputs.update(compiled['source_sha256'])
    inputs['verification/playtest_v019/replay_routes.py'] = sha(Path(__file__))
    inputs['verification/playtest_v019/record_missions.py'] = sha(ROOT/'verification/playtest_v019/record_missions.py')
    inputs[(EVIDENCE/'recording_provenance.json').relative_to(ROOT).as_posix()] = sha(EVIDENCE/'recording_provenance.json')
    for name in ['A','B','B_fire']:
        p = EVIDENCE/f'route_{name}_input.jsonl'
        inputs[p.relative_to(ROOT).as_posix()] = sha(p)
    assert all(sha(ROOT/n)==v for n,v in inputs.items())
    results = [run(0,'A'),run(1,'B')]
    fire_result = run(1,'B_fire')
    assert all(sha(ROOT/n)==v for n,v in inputs.items())
    report = {'version':'0.19','passed':True,'complete_layouts':[0,1],
              'input_only':True,'hardware_opened':False,'tests':results,
              'alternative_b_fire':fire_result,
              'compiled_binary_sha256':compiled['binary_sha256'],'source_sha256':inputs,'trace_origin':{'all':'Retained v0.17 normal-key inputs, freshly observed on v0.19; see recording_provenance.json. Then exact new-state replay.'},
              'scope':'Exact state replay of observed input-only production game/world/material RTL missions. Both real seeds, normal reset, no state/RAM pokes. Not UART/VGA wire, human timing or physical-board proof.',
              'timing_limitation':'These are known-route virtual-tick scripts; 8-12 minute first-human-play target remains unverified.'}
    (ROOT/'build/reports/playtest_validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print('COMPLETE_MISSIONS_PASS',flush=True)

if __name__ == '__main__':
    main()
