"""Meaningful RTL checks, exact RGB444 frame capture, and evidence report."""
from pathlib import Path
import argparse
import concurrent.futures
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
REPORTS=ROOT/'build/reports'

def asset_contract():
    cfg=json.loads((ROOT/'project.json').read_text(encoding='utf-8'))
    def words(name):return [int(v,16) for v in (ROOT/'assets'/name).read_text().split()]
    bg=words('background_native.hex');world=words('world.hex');atlas=words('object_atlas.hex');palette=words('palette.hex')
    assert len(bg)==640*416 and max(bg)<64, 'native background capacity'
    tones=words('rock_tones.hex');scene=words('scene_native.hex')
    assert len(tones)==len(bg) and max(tones)<8, 'painted rock capacity'
    assert scene==[b|(s<<6) for b,s in zip(bg,tones)] and max(scene)<512, 'nine-bit scene packing'
    assert len(world)==cfg['world_width']*cfg['world_height'], 'world capacity'
    assert len(atlas)==cfg['actor_words'] and max(atlas)<128, 'native actor atlas capacity'
    assert len(palette)==128 and max(palette)<4096, 'RGB444 palette'
    assert len(words('terrain_atlas.hex'))==1024 and max(words('terrain_atlas.hex'))<(1<<20), 'autotile atlas'
    assert len(words('masonry.hex'))==4096 and max(words('masonry.hex'))<12, 'masonry shades'
    assert len(words('light.hex'))==4096 and max(words('light.hex'))<16, 'radial light'
    assert len(words('material_macro.hex'))==4096 and max(words('material_macro.hex'))<4096, 'material macro patterns'
    for prefix,data in [('scene',scene),('world',world),('actor',atlas)]:
        banks=sorted((ROOT/'assets').glob(prefix+'_[0-9][0-9].hex'))
        assert [v for p in banks for v in words(p.name)]==data, 'bank packing changed '+prefix
        assert all(len(words(p.name))<=4096 for p in banks), 'oversize physical bank'
    assert all(world[20*160+x]==6 for x in range(8,33)), 'immutable refill pad'
    assert all(world[53*160+x]==6 for x in range(74,86)), 'immutable relay support'
    assert len(set(tuple(atlas[i*1280:(i+1)*1280]) for i in range(10)))==10, 'distinct actor frames'
    help_bits=words('help_cn.hex');assert len(help_bits)==32768 and max(help_bits)<=1
    help_image=Image.open(ROOT/'assets/help_cn.png').convert('1')
    assert [int(bool(v)) for v in help_image.get_flattened_data()]==help_bits,'Chinese tile packing'
    image=Image.open(ROOT/'assets/background.png').convert('RGB')
    preview=list(image.get_flattened_data() if hasattr(image,'get_flattened_data') else image.getdata())
    colors=[tuple(((c>>s)&15)*17 for s in (8,4,0)) for c in palette]
    assert all(colors[v]==preview[i+32*640] for i,v in enumerate(bg)), 'native background pixel packing'
    return {'passed':True,'background_words':len(bg),'world_cells':len(world),'palette_entries':128,'actor_frames':10}

def run_one(name,iverilog,vvp):
    start=time.monotonic()
    binary=REPORTS/(name+'.vvp')
    sources=[p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'rtl').glob('*.v')) if p.name!='as_minisys_top.v' or name=='top_reset']
    compile_cmd=[iverilog,'-g2012','-Wall','-I','rtl','-s','tb_'+name,'-o',str(binary.relative_to(ROOT)),*sources,'tests/tb_'+name+'.sv']
    c=subprocess.run(compile_cmd,cwd=ROOT,capture_output=True,text=True)
    log=c.stdout+c.stderr
    if c.returncode:
        (REPORTS/(name+'.log')).write_text(log,encoding='utf-8')
        return {'test':name,'kind':'rtl_functional','passed':False,'phase':'compile','log':log[-3000:]}
    try:
        # Isolated flow also receives Windows foreground-equivalent priority;
        # preserve the 420s host bound and every RTL cycle assertion.
        priority=getattr(subprocess,'HIGH_PRIORITY_CLASS',0) if name=='flow' else 0
        if name=='visual_frames':
            # Independent controlled fixtures share no state; preserve every
            # complete frame/alignment assertion while using spare host cores.
            from prepare_visual_states import NAMES
            ranges=[(i,min(i+5,len(NAMES))) for i in range(0,len(NAMES),5)]
            def capture_slice(bounds):
                first,last=bounds
                return subprocess.run([vvp,str(binary.relative_to(ROOT)),f'+FIRST={first}',f'+LAST={last}'],cwd=ROOT,capture_output=True,text=True,timeout=3600)
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:runs=list(pool.map(capture_slice,ranges))
            for item in runs:log+=item.stdout+item.stderr
            totals=re.findall(r'VISUAL_FRAMES_PASS frames=(\d+) pixels=(\d+)',log)
            passed=(all(item.returncode==0 and 'VISUAL_FRAMES_PASS' in item.stdout for item in runs)
                    and sum(int(a) for a,b in totals)==len(NAMES)
                    and sum(int(b) for a,b in totals)==len(NAMES)*307200)
        else:
            r=subprocess.run([vvp,str(binary.relative_to(ROOT))],cwd=ROOT,capture_output=True,text=True,creationflags=priority,timeout=3600 if name in ('seed_sand','liquids') else 2400 if name=='dive_world' else 1200 if name=='capture' else 420)
            log+=r.stdout+r.stderr
            passed=r.returncode==0 and name.upper()+'_PASS' in r.stdout
    except subprocess.TimeoutExpired as error:
        passed=False
        partial=error.stdout or b''
        log+=(partial.decode('utf-8',errors='replace') if isinstance(partial,bytes) else partial)+'\nHOST_TIMEOUT\n'
    (REPORTS/(name+'.log')).write_text(log,encoding='utf-8')
    return {'test':name,'kind':'full_frame_capture' if name in ('capture','visual_frames') else 'rtl_functional','passed':passed,'seconds':round(time.monotonic()-start,3),'log':log[-1300:]}

def decode_captures():
    from reference_native import check_scene
    frames=[];result={}
    from prepare_visual_states import NAMES
    for name in ['title','play','physics',*NAMES]:
        values=[int(x,16) for x in (REPORTS/(name+'.rgb12')).read_text().split()]
        if len(values)!=640*480:raise ValueError('incomplete capture: '+name)
        colors=[tuple(((v>>s)&15)*17 for s in (8,4,0)) for v in values]
        im=Image.new('RGB',(640,480));im.putdata(colors)
        im.save(REPORTS/(name+'_640x480.png'))
        reference=check_scene(ROOT,name,values)
        # Inspection thumbnail only; rendering is now native 640x480.
        logical=Image.new('RGB',(320,240))
        logical.putdata([colors[y*2*640+x*2] for y in range(240) for x in range(320)])
        logical.save(REPORTS/(name+'_thumbnail_320x240.png'))
        (REPORTS/(name+'_320x240.png')).unlink(missing_ok=True)
        frames.append(values)
        if name.startswith('fixture_'):(REPORTS/(name+'_evidence.txt')).write_text('Controlled state/position/resources or fixed world snapshot; actual streaming RTL RGB, not a human playthrough or physical-board capture.\n')
        result[name]={'pixels':len(values),'colors':len(set(values)),
                      'png':(REPORTS/(name+'_640x480.png')).relative_to(ROOT).as_posix(),
                      'native_reference':reference,'evidence_level':'controlled renderer/game fixture' if name.startswith('fixture_') else 'integrated core RTL'}
    changed=sum(a!=b for a,b in zip(frames[1],frames[2]))
    if changed==0:raise ValueError('no change between game and physics frames')
    result['changed_pixels_after_physics']=changed
    return result

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--unit-only',action='store_true')
    ap.add_argument('--smoke',action='store_true',help='Under-five-minute functional profile; never qualifies a release alone')
    ap.add_argument('--rerun',nargs='+',help='Merge selected fresh tests only when RTL/HEX inputs exactly match the full report')
    ap.add_argument('--decode-existing',action='store_true',help='Verify/decode saved frames from a passed capture with identical RTL/HEX')
    ap.add_argument('--iverilog',default=shutil.which('iverilog') or 'D:/iverilog/bin/iverilog.exe')
    ap.add_argument('--vvp',default=shutil.which('vvp') or 'D:/iverilog/bin/vvp.exe')
    suite_started=time.monotonic()
    args=ap.parse_args();REPORTS.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(ROOT/'tools/check_controller.py')],cwd=ROOT,check=True)
    subprocess.run([sys.executable,str(ROOT/'tools/make_assets.py')],cwd=ROOT,check=True)
    assets=asset_contract()
    from liquid_reference import write_cases
    write_cases(ROOT)
    def fingerprints():return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
        for folder in ['rtl','assets'] for p in sorted((ROOT/folder).rglob('*'))
        if p.is_file() and (folder=='rtl' or p.suffix=='.hex' or p.name in ('help_cn.png','ui_layout.json'))}
    def verification_fingerprints():
        paths=list((ROOT/'tests').glob('*.sv'))+[ROOT/'tools'/n for n in ['check.py','reference_native.py','ui_reference.py','mission_reference.py','feedback_reference.py','enemy_reference.py','mission_layouts.py','liquid_reference.py','prepare_visual_states.py','check_reference_guard.py','compare_visuals.py','check_visual_review.py']]
        return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
    def test_counts(results):
        return {'rtl_functional':sum(r.get('kind')=='rtl_functional' for r in results),
                'full_frame_capture':sum(r.get('kind')=='full_frame_capture' for r in results),'total':len(results)}
    (REPORTS/'replay_trace.hex').write_text('00000000000065\n00000000000070\nffffffffffffff\n',encoding='ascii')
    input_before=fingerprints();verification_before=verification_fingerprints()
    names=['enemy_game','enemies','rock_support','physics_idle','supply','level_identity','rescue','building','dive_rules','dive_world','feedback','audio','sound_events','mission_markers','expedition','input_safety','campaign','ui_pages','input_replay','uart_echo','text_bounds','game_evidence','game_terminal','material','banked_memory','scene_cache','world','flow','liquids','granular','pour','seed_sand','uart','uart_line','game','environment','game_stress','top_reset','hud','overhead_hp','render_fx','liquid_surface']
    if args.decode_existing:
        previous=json.loads((REPORTS/'validation.json').read_text(encoding='utf-8'))
        if {**previous['rtl_sha256'],**previous['asset_sha256']}!=input_before or not any(r['test']=='capture' and r['passed'] for r in previous['tests']):
            raise SystemExit('Saved capture requires passed capture and identical RTL/HEX')
        previous['captures']=decode_captures()
        from check_reference_guard import check as check_reference_guard
        previous['reference_mutation_guard']=check_reference_guard(ROOT)
        previous['passed']=all(r['passed'] for r in previous['tests']) and input_before==fingerprints()
        (REPORTS/'validation.json').write_text(json.dumps(previous,ensure_ascii=False,indent=2),encoding='utf-8')
        print('SAVED_CAPTURE_REFERENCE_PASS')
        return 0 if previous['passed'] else 1
    if args.rerun:
        previous=json.loads((REPORTS/'validation.json').read_text(encoding='utf-8'))
        old_inputs={**previous['rtl_sha256'],**previous['asset_sha256']}
        changed={p for p in set(old_inputs)|set(input_before) if old_inputs.get(p)!=input_before.get(p)}
        if changed:raise SystemExit('Selected rerun requires identical RTL/HEX; use a full suite for hardware changes')
        old_verification=previous.get('verification_sha256',{})
        verification_changed={p for p in set(old_verification)|set(verification_before) if old_verification.get(p)!=verification_before.get(p)}
        allowed={f'tests/tb_{n}.sv' for n in args.rerun}
        if verification_changed-allowed:raise SystemExit('Verification code changed outside selected tests; use a full suite')
        if not set(args.rerun).issubset(set(names)|{'capture','visual_frames'}):raise SystemExit('Unknown selected test')
        if 'visual_frames' in args.rerun:
            from prepare_visual_states import prepare
            prepare(ROOT)
        if args.rerun==['liquids','seed_sand']:
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                fresh=list(pool.map(lambda n:run_one(n,args.iverilog,args.vvp),args.rerun))
        else:fresh=[run_one(n,args.iverilog,args.vvp) for n in args.rerun]
        previous['tests']=[r for r in previous['tests'] if r['test'] not in args.rerun]+fresh
        if any(r['test'] in ('capture','visual_frames') and r['passed'] for r in fresh):
            previous['captures']=decode_captures()
            from check_reference_guard import check as check_reference_guard
            previous['reference_mutation_guard']=check_reference_guard(ROOT)
        previous['passed']=all(r['passed'] for r in previous['tests']) and input_before==fingerprints() and 'captures' in previous
        previous['selected_rerun']=args.rerun
        previous['verification_sha256']=verification_before
        previous['test_counts']=test_counts(previous['tests'])
        (REPORTS/'validation.json').write_text(json.dumps(previous,ensure_ascii=False,indent=2),encoding='utf-8')
        for r in fresh:print(r['test'],'PASS' if r['passed'] else 'FAIL',r.get('log','') if not r['passed'] else '')
        return 0 if previous['passed'] else 1
    if args.smoke:names=['enemy_game','enemies','rock_support','supply','level_identity','rescue','building','dive_rules','feedback','audio','sound_events','mission_markers','expedition','input_safety','campaign','ui_pages','uart_echo','text_bounds','game','environment','game_terminal','hud','overhead_hp','render_fx','liquid_surface']
    results=[]
    if 'flow' in names:
        # Keep flow's existing 420s wall budget: do not starve it behind other
        # long material simulations. No assertion or cycle watchdog changes.
        results.append(run_one('flow',args.iverilog,args.vvp));names.remove('flow')
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        # Core capture writes its own files and can use an idle worker while
        # long material fixtures finish. Visual fixtures depend on those worlds.
        scheduled=names+([] if args.unit_only or args.smoke else ['capture'])
        results.extend(pool.map(lambda n:run_one(n,args.iverilog,args.vvp),scheduled))
    if not args.unit_only and not args.smoke:
        from prepare_visual_states import prepare
        prepare(ROOT)
        results.append(run_one('visual_frames',args.iverilog,args.vvp))
    report={'version':json.loads((ROOT/'project.json').read_text(encoding='utf-8'))['version'],
            'evidence_level':'RTL simulation; not a physical-board test','tests':results,
            'test_counts':test_counts(results),'code_coverage_measured':False,'whole_soc_formal':False,
            'functional_bins':{'panel_modes_checked':6,'text_coordinates_checked':1201152,'uart_echo_byte_values':256},
            'assets':assets,'passed':all(x['passed'] for x in results),'board_tested':False,'profile':'smoke' if args.smoke else 'nightly'}
    if not args.unit_only and not args.smoke and report['passed']:
        try:
            report['captures']=decode_captures()
            from check_reference_guard import check as check_reference_guard
            report['reference_mutation_guard']=check_reference_guard(ROOT)
        except Exception as e:report['passed']=False;report['capture_error']=str(e)
    report['rtl_sha256']={p:v for p,v in input_before.items() if p.startswith('rtl/')}
    report['asset_sha256']={p:v for p,v in input_before.items() if p.startswith('assets/')}
    report['verification_sha256']=verification_before
    if input_before!=fingerprints() or verification_before!=verification_fingerprints():report['passed']=False;report['input_changed_during_test']=True
    report['wall_seconds']=round(time.monotonic()-suite_started,3)
    if args.smoke and report['wall_seconds']>300:report['passed']=False;report['host_time_budget_exceeded']=True
    (REPORTS/('smoke_validation.json' if args.smoke else 'validation.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    for r in results:print(r['test'], 'PASS' if r['passed'] else 'FAIL',r.get('seconds',''))
    if not report['passed']:
        for r in results:
            if not r['passed']:print(r.get('log',''))
    print('ALIEN_SANDBOX_RTL_'+('PASS' if report['passed'] else 'FAIL'))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
