"""Curated release trees. Runtime, source and raw evidence are separate."""
from pathlib import Path
import hashlib,json,shutil,subprocess,time,zipfile

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def export(root,stage,state,vivado='D:/vivado/2023.2/bin/vivado.bat'):
    tag='v'+state['version'].replace('.','');base=stage.parent/('alien_sandbox_'+tag+'_release_tree')
    # A new staging generation avoids deleting/reusing any older delivery.
    generation=base/str(time.time_ns());generation.mkdir(parents=True,exist_ok=False)
    reports=root/'build/reports';outputs=[]
    frame_names=[n for n,v in state['verification']['captures'].items() if isinstance(v,dict)]
    report_names=['validation','controller_validation','formal_validation','runtime_dependency_validation','synth_cache_validation',
                  'synth_cache_replay_validation','reference_guard_validation','relocation_validation','liquid_motion_validation',
                  'controller_exe_validation','smoke_validation','visual_review_validation','acceptance_tools_validation','help_init_validation','controller_replay_validation',
                  'audio_impl_validation','audio_demo_validation','expedition_stress_validation','seed_init_validation','seed_native_validation','scene_fixture_validation','flow_recheck_history','playtest_validation','joint_pressure_validation','host_pressure_validation','level_identity_validation','manual_validation','supply_route_validation','physics_idle_validation','enemy_tactical_validation','core_motion_validation','rockfall_input_validation']
    common=['VERSION','START_HERE.md','CHANGELOG.md','LICENSE','THIRD_PARTY_NOTICES.md','board_measurements.template.json','ACCEPTANCE.json','游戏说明书.pdf']
    def copy(src,dst):
        dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
    def directory(src,dst):shutil.copytree(src,dst,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc',
        'board_stress.py','board_stress_host.py','prepare_board_recheck.py','finalize_board_recheck.py'))
    for role in ['board','source','evidence']:
        out=generation/('alien_sandbox_'+tag+'_'+role);out.mkdir()
        for name in common:copy(root/name,out/name)
        for name in ['BOARD_ACCEPTANCE.md','KNOWN_ISSUES.md','VALIDATION.md','BRAM_BUDGET.md','REBUILD.md','SERIAL_RECOVERY.md','ACCEPTANCE_V019.md','PLAYTEST_V019.md','INPUT_REPLAY.md','BUZZER.md','GAMEPLAY.md']:
            copy(root/'docs'/name,out/'docs'/name)
        copy(root/'tools/verify_bundle.py',out/'tools/verify_bundle.py')
        copy(stage/state['bitstream'],out/state['bitstream'])
        for name in report_names:copy(reports/(name+'.json'),out/'build/reports'/(name+'.json'))
        for name in frame_names:
            copy(reports/(name+'_640x480.png'),out/'build/reports'/(name+'_640x480.png'))
        copy(reports/'liquid_motion.gif',out/'build/reports/liquid_motion.gif')
        copy(reports/'fpga_sfx_demo.wav',out/'build/reports/fpga_sfx_demo.wav')
        copy(reports/'level_comparison.png',out/'build/reports/level_comparison.png')
        directory(root/'docs/hardware_evidence',out/'docs/hardware_evidence')
        for name in ['summary.json','utilization.rpt','timing.rpt','drc.rpt','route.rpt','cdc.rpt','io.rpt','clocks.rpt','memory_cells.csv']:
            copy(stage/'build/reports/native'/name,out/'build/reports/native'/name)
        if role in ('board','source'):
            for name in ['START_CONTROLLER.cmd','requirements-runtime.lock','scripts/start_controller.ps1','tools/controller.py','tools/controller_support.py','tools/watch_usb.ps1','tools/summarize_session.py','assets/bgm.wav']:
                copy(root/name,out/name)
            copy(root/'build/controller_bin/AlienSandboxController.exe',out/'AlienSandboxController.exe')
            directory(root/'vendor',out/'vendor')
        if role=='source':
            for folder in ['rtl','assets','constraints','scripts','tools','tests','formal']:directory(root/folder,out/folder)
            for name in ['README.md','as_play_top.sv','play_server.cpp','build.py','replay_routes.py',
                         'terminal_controls.py','pressure.py','unlocked_pressure.py','cargo_recovery.py','controller_fault_stress.py','collect_results.py','record_missions.py','ship_return.py','route_b.py','idle_probe.py','core_capture.cpp','material_probe.cpp','enemy_tactical.py','rockfall_input.py']:
                copy(root/'verification/playtest_v019'/name,out/'verification/playtest_v019'/name)
            directory(root/'art/source',out/'art/source')
            copy(root/'art/generation_prompts.md',out/'art/generation_prompts.md')
            for name in ['README.md','AGENTS.md','project.json','requirements.txt','requirements-verification.txt','requirements-build.txt','requirements-manual.txt','OPEN_PROJECT.cmd']:
                copy(root/name,out/name)
            portable_config=json.loads((out/'project.json').read_text(encoding='utf-8'))
            portable_config['build_stage']='.'
            (out/'project.json').write_text(json.dumps(portable_config,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            for name in ['02_接线与下板操作.md','03_验证与剩余事项.md']:copy(root/'docs'/name,out/'docs'/name)
            copy(root/'docs/decisions/0001_independent_fpga.md',out/'docs/decisions/0001_independent_fpga.md')
            copy(root/'docs/decisions/0007_audio_and_expeditions.md',out/'docs/decisions/0007_audio_and_expeditions.md')
            copy(root/'docs/decisions/0008_three_dives.md',out/'docs/decisions/0008_three_dives.md')
            copy(stage/'scripts/budget.tcl',out/'scripts/budget.tcl')
            (out/'.alien_sandbox_build_root').write_text('.')
            # Create a fresh, unbuilt XPR, not the producer's completed run tree.
            with (generation/'create_portable_project.log').open('w',encoding='utf-8') as log:
                subprocess.run([vivado,'-mode','batch','-source','scripts/create_project.tcl','-tclargs','create'],cwd=out,stdout=log,stderr=subprocess.STDOUT,check=True)
            # Retain only the XPR from project creation; new products are empty.
            # ZIP selection below excludes every cache/run/generated directory.
        elif role=='board':
            (out/'README.md').write_text('# v0.19 下板包\n\n先看游戏说明书.pdf第1–2页，再读START_HERE.md。手动JTAG加载位流，双击AlienSandboxController.exe选口；无需Python。A19板卡音效，M静音；BANK储备/营地/回收规则见docs/GAMEPLAY.md。按无可用Flash处理，不提供Flash启动。实机验收见docs/ACCEPTANCE_V019.md。\n',encoding='utf-8')
        else:
            (out/'README.md').write_text('# v0.19 原始证据包\n\n当前位流/DCP、原始RGB与音效比特/日志。下板用board包，重建/参考复算用source包。WAV是RTL试听，不是板卡录音；主机/RTL/实现证据不代表实机验收。\n',encoding='utf-8')
        if role in ('source','evidence'):
            directory(root/'build/playtest_v019/evidence',out/'build/playtest_v019/evidence')
            directory(root/'build/playtest_v019/input_streams',out/'build/playtest_v019/input_streams')
            directory(root/'build/physics_v019/idle_v019',out/'build/physics_v019/idle_v019')
            directory(root/'build/reports/core_motion',out/'build/reports/core_motion')
            if role=='evidence':
                for name in ['capture_idle_A','capture_idle_B','capture_tactical','capture_rockfall']:
                    directory(root/'build/physics_v019'/name,out/'build/physics_v019'/name)
            if role=='evidence':
                directory(root/'build/physics_v019/baseline_v018/capture_idle',out/'build/physics_v019/baseline_v018/capture_idle')
                copy(root/'build/physics_v019/baseline_400.hex',out/'build/physics_v019/baseline_400.hex')
            copy(root/'build/manual_v019/metadata.json',out/'build/manual_v019/metadata.json')
            if role=='evidence':
                for page in range(1,7):
                    copy(root/f'build/manual_v019/page_{page}.png',out/f'build/manual_v019/page_{page}.png')
            copy(reports/'synth_cache/cache_netlist.v',out/'build/reports/synth_cache/cache_netlist.v')
            for name in ['seed_native_netlist.v','tb_seed_native.sv','export.log','compile.log','sim.log']:
                copy(reports/'seed_native'/name,out/'build/reports/seed_native'/name)
            for name in frame_names:
                for ext in ['_world.hex','_state.json']:copy(reports/(name+ext),out/'build/reports'/(name+ext))
                if role=='evidence':copy(reports/(name+'.rgb12'),out/'build/reports'/(name+'.rgb12'))
            for name in ['liquids_intact.hex','liquids_open96.hex','liquids_open192.hex','visual_states.hex','liquid_cases.hex','replay_trace.hex']:
                copy(reports/name,out/'build/reports'/name)
            for name in [t['test']+'.log' for t in state['verification']['tests']]+['structural_lint.log','text_formal.log','runtime_install.log','synth_cache_replay.log','relocation_build.log','controller_exe_build.log','usb_observation_v019_final.jsonl','help_init.log','audio_impl.log','audio_demo.log','seed_init.log','fpga_sfx.u8']:
                copy(reports/name,out/'build/reports'/name)
            if json.loads((reports/'flow_recheck_history.json').read_text(encoding='utf-8')).get('original_flow'):
                copy(reports/'flow_initial_host_timeout.log',out/'build/reports/flow_initial_host_timeout.log')
            for folder in ['audio_demo','expedition_stress']:
                for path in (root/'build'/folder).iterdir():
                    if path.is_file() and path.suffix in ('.sv','.log'):copy(path,out/'build'/folder/path.name)
        if role=='evidence':copy(stage/'build/reports/native/alien_sandbox_routed.dcp',out/'build/reports/native/alien_sandbox_routed.dcp')
        bundle_state={k:v for k,v in state.items() if k!='verification'}
        bundle_state['package_role']=role;bundle_state['project_to_open']='vivado/alien_sandbox.xpr' if role=='source' else None
        if role in ('board','source'):
            bundle_state['controller_executable']={**bundle_state['controller_executable'],'exe_path':'AlienSandboxController.exe'}
        (out/'PROJECT_STATE.json').write_text(json.dumps(bundle_state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        (out/'SOURCE_INPUTS.json').write_text(json.dumps(state['source_inputs_sha256'],indent=2)+'\n')
        inside={'version':state['version'],'passed':True,'scope':'Content/source/bitstream/report gates before archive creation',
                'package_role':role,'source_and_native_match':True,'bitstream_sha256':state['bitstream_sha256'],
                'archive_sha256_location':'external .zip.sha256 sidecar; omitted inside to avoid self-reference','board_tested':False}
        (out/'package_validation.json').write_text(json.dumps(inside,indent=2)+'\n')
        def included(p):
            rel=p.relative_to(out)
            return p.is_file() and not any(part in ('.Xil','__pycache__') or part.endswith(('.cache','.runs','.gen','.hw','.sim','.ip_user_files')) for part in rel.parts) and p.suffix not in ('.jou','.vvp','.pyc','.str','.lck','.pb') and p.name not in ('vivado.log','BUNDLE_MANIFEST.json')
        files=sorted(p for p in out.rglob('*') if included(p))
        manifest={p.relative_to(out).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in files}
        (out/'BUNDLE_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n');files.append(out/'BUNDLE_MANIFEST.json')
        archive=root/'build'/('alien_sandbox_'+tag+'_'+role+'.zip')
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in files:z.write(p,out.name+'/'+p.relative_to(out).as_posix())
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            for name,info in manifest.items():
                data=z.read(out.name+'/'+name);assert len(data)==info['bytes'] and hashlib.sha256(data).hexdigest()==info['sha256'],name
        digest=sha(archive);archive.with_suffix('.zip.sha256').write_text(digest+'  '+archive.name+'\n')
        # Exercise recipient verification without COM/JTAG or a GUI.
        subprocess.run(['python',str(out/'tools/verify_bundle.py')],cwd=out,check=True)
        outputs.append({'role':role,'bundle':str(archive),'bytes':archive.stat().st_size,'sha256':digest,'entries':len(files),'release_tree':str(out)})
    return outputs
