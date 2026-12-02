"""Bind the additional gameplay/host pressure results to a curated release."""
from pathlib import Path
import hashlib,json,shutil,time

ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'build/playtest_v019'
EVIDENCE=WORK/'evidence'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))

def main():
    wanted=[ROOT/'build/reports/playtest_validation.json', WORK/'pressure/validation.json',
            WORK/'checks/host_pressure.json', EVIDENCE/'terminal_controls.json',
            WORK/'pressure_unlocked/validation.json', EVIDENCE/'cargo_recovery/validation.json']
    start=time.monotonic()
    while True:
        try:
            reports=[read(p) for p in wanted]
            ready=all(v.get('version')=='0.19' and v.get('passed') for v in reports)
        except (OSError,ValueError):ready=False
        if ready:break
        if time.monotonic()-start>3600:raise SystemExit('Additional QA incomplete; no acceptance produced')
        time.sleep(5)
    play,pressure,host,terminal,unlocked,cargo=reports
    # A previous collation may have bound this postprocessor. Runtime inputs
    # remain immutable; bind the current postprocessor again at output below.
    play['source_sha256'].pop('verification/playtest_v019/collect_results.py',None)
    assert play['complete_layouts']==[0,1] and play['input_only']
    assert play['alternative_b_fire']['passed'] and play['alternative_b_fire']['won_controls_frozen']
    assert all(t['won_controls_frozen'] and t['won_single_R_restarts'] for t in play['tests'])
    assert pressure['actions']==20000 and len(pressure['tests'])==2
    assert all(t['map_checks']==100 and t['actions']==10000 for t in pressure['tests'])
    assert unlocked['actions']==20000 and len(unlocked['tests'])==2
    assert all(t['map_checks']==100 and t['actions']==10000 and t['initial_bank']==4
               and t['initial_ore']==16 and t['successful_lava_stroke_before_random']
               and t['tools_observed']==[0,1,2,3,4,5] for t in unlocked['tests'])
    assert host['connection_generations']==1000 and host['exe_launches']==10
    assert host['pending']==0 and host['no_implicit_reconnect']
    assert terminal['natural_oxygen_death'] and terminal['pause_and_failed_controls_frozen']
    assert len(cargo['tests'])==2 and all(t['passed'] and t['deposited']['bank']==6
                                        and t['deposited']['deaths']==1 for t in cargo['tests'])
    for report in reports:
        assert report['hardware_opened'] is False
        for n,v in report['source_sha256'].items():assert sha(ROOT/n)==v,(n,'QA source changed')
    artifacts={}
    def copy(src,dest):
        dest=EVIDENCE/dest;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dest);artifacts[dest.relative_to(ROOT).as_posix()]=sha(dest)
    copy(WORK/'compiled_manifest.json','compiled_manifest.json')
    for phase,report in [('pressure',pressure),('pressure_unlocked',unlocked)]:
        for layout in [0,1]:
            copy(WORK/f'{phase}/layout_{layout}.jsonl',f'{phase}/layout_{layout}.jsonl')
            copy(WORK/f'{phase}/layout_{layout}.json',f'{phase}/layout_{layout}.json')
            copy(WORK/f'{phase}/map_{layout}.hex',f'{phase}/map_{layout}_final.hex')
            assert sha(EVIDENCE/f'{phase}/layout_{layout}.jsonl')==report['tests'][layout]['trace_sha256']
            if phase=='pressure_unlocked':
                mask=0
                for line in (EVIDENCE/f'{phase}/layout_{layout}.jsonl').read_text().splitlines():
                    words=json.loads(line)['state']['stats_words']
                    mask|=(sum(v<<(32*i) for i,v in enumerate(words))>>105)&63
                assert mask==63,('missing successful tool write',layout,mask)
                report['tests'][layout]['successful_tool_mask']=mask
    for path in Path(host['exe_probe_directory']).glob('*'):
        if path.is_file():copy(path,'host_probes/'+path.name)
    for label in ['A','B']:
        for tag in ['bank4','water_mined','bank6','sand_mined','evac','won']:
            for suffix in ['.png','_state.json']:
                p=ROOT/f'build/playtest_v019/route_{label}_{tag}{suffix}'
                if p.exists():copy(p,f'material_debug/route_{label}_{tag}{suffix}')
    for p in [WORK/'pressure_run.log',WORK/'unlocked_pressure_run.log',WORK/'cargo_recovery_run.log',WORK/'host_run.log',WORK/'terminal_controls_run.log',WORK/'replay_routes_run.log']:
        copy(p,'logs/'+p.name)
    pressure['unlocked_phase']=unlocked
    pressure['total_actions']=40000
    pressure['total_physics_commits']=sum(t['physics_commits'] for v in [pressure,unlocked] for t in v['tests'])
    pressure['source_sha256'].update(unlocked['source_sha256'])
    pressure['source_sha256'].update(cargo['source_sha256'])
    pressure['cargo_recovery']=cargo
    pressure['directed_cargo_recoveries']=2
    for path in (EVIDENCE/'cargo_recovery').glob('*'):
        if path.is_file():artifacts[path.relative_to(ROOT).as_posix()]=sha(path)
    for label in ['A','B']:
        path=EVIDENCE/f'route_{label}_input.jsonl'
        pressure['source_sha256'][path.relative_to(ROOT).as_posix()]=sha(path)
    pressure['artifacts']=artifacts
    host['controller_exe_sha256']=read(ROOT/'build/reports/controller_exe_validation.json')['exe_sha256']
    host['probe_artifacts']={k:v for k,v in artifacts.items() if '/host_probes/' in k}
    terminal_path=EVIDENCE/'terminal_controls.json'
    play['terminal_controls']={'path':terminal_path.relative_to(ROOT).as_posix(),'sha256':sha(terminal_path),
                               'natural_oxygen_death':True,'paused_and_failed_inputs_frozen':True}
    play['source_sha256'].update(terminal['source_sha256'])
    play['source_sha256'][terminal_path.relative_to(ROOT).as_posix()]=sha(terminal_path)
    for name,report in [('playtest',play),('joint_pressure',pressure),('host_pressure',host)]:
        report['source_sha256']['verification/playtest_v019/collect_results.py']=sha(Path(__file__))
        (ROOT/f'build/reports/{name}_validation.json').write_text(json.dumps(report,indent=2)+'\n')
        (EVIDENCE/f'{name}_validation.json').write_text(json.dumps(report,indent=2)+'\n')
    (EVIDENCE/'README.txt').write_text(
        'v0.19 additional automated gameplay and pressure evidence\n'
        'route_A/B_input.jsonl: observed normal-key traces, replayed against current production RTL/seeds.\n'
        'route_A/B_replay.json: exact state agreement, both ORE32 BANK8 WIN and zero deaths. B_fire adds a second complete fire-shaft escape.\n'
        'won_* and failed_*/pause_*: actual RAM dumps before/after forbidden gameplay input; byte-identical.\n'
        'terminal_controls: natural oxygen exhaustion, input freeze and retry without internal writes.\n'
        'pressure: 10,000 legal actions per layout from spawn.\n'
        'pressure_unlocked: 10,000 more per layout after normal-key BANK4/relay setup and a successful lava stroke; all six tools observed.\n'
        'cargo_recovery: normal-key acquisition of 2C, natural oxygen death, camp retry, physical retrieval and BANK6 deposit in both layouts.\n'
        'host_probes: 10 frozen EXE probes with Python absent from PATH; fake serial only.\n'
        'material_debug PNGs are labelled material-memory diagrams, NOT renderer/VGA captures.\n'
        'Actual VGA pixel evidence is in the normal capture reports. No physical board was opened/programmed.\n'
        'This is not human first-play timing, physical UART soak, measured VGA/audio or thermal proof.\n',encoding='utf-8')
    print('ADDITIONAL_QA_ACCEPTANCE_PASS',pressure['total_actions'],host['connection_generations'],flush=True)

if __name__=='__main__':main()
