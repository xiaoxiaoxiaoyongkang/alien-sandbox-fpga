"""Gate the current release, then export curated board/source/evidence packages."""
from pathlib import Path
import argparse,hashlib,json,re
from release_bundle import export
ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'project.json').read_text(encoding='utf-8'))
VERSION=CONFIG['version'];TAG='v'+VERSION.replace('.','')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def report(name,hashes=True):
    data=read(ROOT/'build/reports'/name)
    if not data.get('passed') or data.get('version')!=VERSION:raise SystemExit('Missing current passed report: '+name)
    if hashes:
        for name,digest in data.get('source_sha256',{}).items():
            if sha(ROOT/name)!=digest:raise SystemExit('Report source changed: '+name)
    return data

def main():
    ap=argparse.ArgumentParser();local=ROOT/'build/local_build.json'
    ap.add_argument('--stage',type=Path,default=Path(read(local)['stage']) if local.exists() else None)
    ap.add_argument('--vivado',default='D:/vivado/2023.2/bin/vivado.bat');a=ap.parse_args()
    if a.stage is None:ap.error('Pass --stage for the completed native build')
    stage=a.stage.resolve()
    if not (stage/'.alien_sandbox_build_root').exists():raise SystemExit('Not an owned build stage')
    if (stage/'NOT_A_RELEASE.txt').exists():raise SystemExit('Superseded candidate; use the current release build')
    validation=report('validation.json',False);controller=report('controller_validation.json')
    formal=report('formal_validation.json');runtime=report('runtime_dependency_validation.json')
    guard=report('reference_guard_validation.json');synth_cache=report('synth_cache_validation.json')
    replay=report('synth_cache_replay_validation.json',False);relocation=report('relocation_validation.json',False)
    motion=report('liquid_motion_validation.json')
    executable=report('controller_exe_validation.json');visual_review=report('visual_review_validation.json');acceptance_tools=report('acceptance_tools_validation.json')
    help_init=report('help_init_validation.json')
    controller_replay=report('controller_replay_validation.json')
    audio_impl=report('audio_impl_validation.json');audio_demo=report('audio_demo_validation.json')
    mission_stress=report('expedition_stress_validation.json');seed_init=report('seed_init_validation.json')
    seed_native=report('seed_native_validation.json')
    playtest=report('playtest_validation.json');joint_pressure=report('joint_pressure_validation.json');host_pressure=report('host_pressure_validation.json')
    level_identity=report('level_identity_validation.json')
    manual=report('manual_validation.json')
    if sha(ROOT/'游戏说明书.pdf')!=manual['pdf_sha256'] or manual['pages']!=6:
        raise SystemExit('Current verified Chinese player manual required')
    physics_idle=report('physics_idle_validation.json');enemies=report('enemy_tactical_validation.json');core_motion=report('core_motion_validation.json');rockfall=report('rockfall_input_validation.json')
    if any(m['stable_updates']<128 for m in physics_idle['maps']) or not enemies['input_only']:raise SystemExit('New physics/enemy proof missing')
    supply_route=report('supply_route_validation.json')
    if not supply_route.get('input_only') or supply_route['wrong_ship']['oxygen']!=40 or supply_route['returned_and_deposited']['bank']!=4:
        raise SystemExit('Input-only first-cargo ship-to-base recovery required')
    if (not level_identity.get('shared_palette') or not level_identity.get('a_structural_delta_validated')
        or level_identity.get('changed_collision_cells',0)<3500
        or not playtest.get('alternative_b_fire',{}).get('passed')):
        raise SystemExit('Distinct playable topology, same-palette initial captures and B escape choices required')
    if (playtest.get('complete_layouts')!=[0,1] or not playtest.get('input_only')
        or joint_pressure.get('actions')!=20000 or joint_pressure.get('total_actions')!=40000
        or not joint_pressure.get('unlocked_phase',{}).get('passed')
        or any(t.get('successful_tool_mask')!=63 for t in joint_pressure.get('unlocked_phase',{}).get('tests',[]))
        or not joint_pressure.get('cargo_recovery',{}).get('passed')
        or joint_pressure.get('directed_cargo_recoveries')!=2
        or host_pressure.get('connection_generations')!=1000):
        raise SystemExit('Complete input-only missions, spawn/unlocked pressure and host evidence required')
    scene_fixtures=report('scene_fixture_validation.json');flow_history=report('flow_recheck_history.json')
    if flow_history['rtl_sha256']!=validation['rtl_sha256']:raise SystemExit('Flow recheck product inputs differ')
    if not audio_impl.get('sequencer_connected') or audio_impl.get('pin')!='A19' or audio_impl.get('bank')!=16:raise SystemExit('Implemented buzzer pin/driver proof missing')
    if sha(ROOT/'build/reports/fpga_sfx_demo.wav')!=audio_demo['wav_sha256']:raise SystemExit('Audio demo differs')
    if not mission_stress.get('water_gate_without_tool_failed_both_layouts') or not mission_stress.get('held_jump_cannot_hover_across_water_gate'):raise SystemExit('Water-gate held-jump counterfactual missing')
    if mission_stress['random_actions']!=400000 or mission_stress['mission_scenarios']!=864:raise SystemExit('Current extended mission stress required')
    smoke=report('smoke_validation.json',False)
    if smoke.get('profile')!='smoke' or smoke.get('wall_seconds',301)>300:raise SystemExit('Five-minute smoke profile is required')
    for group in ['rtl_sha256','asset_sha256','verification_sha256']:
        for name,digest in smoke[group].items():
            if sha(ROOT/name)!=digest:raise SystemExit('Smoke inputs changed: '+name)
    if sha(ROOT/executable['exe_path'])!=executable['exe_sha256']:raise SystemExit('Controller executable differs')
    required={'enemy_game','enemies','rock_support','physics_idle','supply','level_identity','rescue','building','dive_rules','dive_world','feedback','audio','sound_events','mission_markers','expedition','input_safety','campaign','ui_pages','input_replay','uart_echo','text_bounds','game_evidence','game_terminal','material','banked_memory','scene_cache','world','flow','liquids','granular','pour','seed_sand','uart','uart_line','game','environment','game_stress','top_reset','hud','overhead_hp','render_fx','liquid_surface','capture','visual_frames'}
    if required!={t['test'] for t in validation['tests']} or not all(t['passed'] for t in validation['tests']):raise SystemExit('All current functional and raster groups are required')
    captures=[c for c in validation['captures'].values() if isinstance(c,dict)]
    if len(captures)!=24 or any(c['native_reference']['pixels']!=307200 or c['native_reference']['excluded_pixels']!=0 for c in captures):raise SystemExit('Full-raster reference is incomplete')
    for group in ['rtl_sha256','asset_sha256','verification_sha256']:
        for name,digest in validation[group].items():
            if sha(ROOT/name)!=digest:raise SystemExit('Input changed after validation: '+name)
    timeout_changes=validation.get('host_timeout_history',([validation['host_timeout_adjustment']] if validation.get('host_timeout_adjustment') else []))
    for index,change in enumerate(timeout_changes):
        if not change['normalized_previous_checker_match'] or sha(ROOT/change['baseline_checker'])!=change['previous_checker_sha256']:
            raise SystemExit('Recorded host-timeout checker baseline differs')
        expected=timeout_changes[index+1]['previous_checker_sha256'] if index+1<len(timeout_changes) else sha(ROOT/'tools/check.py')
        if change['current_checker_sha256']!=expected:raise SystemExit('Recorded host-timeout checker history differs')
    if sha(ROOT/'build/reports/synth_cache/cache_netlist.v')!=synth_cache['netlist_sha256'] or replay['netlist_sha256']!=synth_cache['netlist_sha256']:raise SystemExit('Cache replay/netlist mismatch')
    if sha(ROOT/'build/reports/liquid_motion.gif')!=motion['gif_sha256']:raise SystemExit('Motion GIF mismatch')
    native=read(stage/'build/reports/native/summary.json')
    if (stage/'build/reports/native/summary.json').stat().st_mtime < (stage/'build_inputs.json').stat().st_mtime:raise SystemExit('Old native report')
    if native['setup_ns']<0 or native['hold_ns']<0 or native['serious_drc'] or not native['resource_ok']:raise SystemExit('Native gate failed')
    if native['bram_tiles']>CONFIG['limits']['bram'] or native['dsp']>CONFIG['limits']['dsp'] or native['lut']>CONFIG['limits']['lut']:raise SystemExit('Resource limit')
    bit=stage/('build/bitstream/alien_sandbox_'+TAG+'.bit')
    if bit.stat().st_mtime < (stage/'build/reports/native/summary.json').stat().st_mtime:raise SystemExit('Stale bitstream')
    inputs={p.relative_to(ROOT).as_posix():sha(p) for folder in ['rtl','assets','constraints'] for p in sorted((ROOT/folder).rglob('*')) if p.is_file() and p.suffix in ('.v','.sv','.vh','.hex','.xdc')}
    if inputs!=read(stage/'build_inputs.json') or any(sha(stage/name)!=digest for name,digest in inputs.items()):raise SystemExit('Source/native inputs differ')
    if inputs!=relocation['source_inputs_sha256'] or not relocation['source_still_matches']:raise SystemExit('Relocation inputs differ')
    if not relocation.get('bit_payload_identical'):raise SystemExit('Relocated build payload differs; investigate before release')
    if sha(stage/'build/reports/native/alien_sandbox_routed.dcp')!=help_init['routed_dcp_sha256']:raise SystemExit('Chinese ROM proof checkpoint differs')
    if sha(stage/'build/reports/native/alien_sandbox_routed.dcp')!=seed_init['routed_dcp_sha256'] or seed_init['cells_checked']!=33280:raise SystemExit('Two-seed ROM proof differs')
    if seed_native['routed_dcp_sha256']!=seed_init['routed_dcp_sha256'] or seed_native['cells_checked']!=33280 or sha(ROOT/seed_native['netlist_path'])!=seed_native['netlist_sha256']:raise SystemExit('Native seed path replay differs')
    if sha(stage/'build/reports/native/alien_sandbox_routed.dcp')!=audio_impl['routed_dcp_sha256']:raise SystemExit('Audio driver proof checkpoint differs')
    art_manifest=read(ROOT/'assets/manifest.json')['art_source_sha256']
    for name,digest in art_manifest.items():
        if sha(ROOT/'art/source'/name)!=digest:raise SystemExit('Art source mismatch')
    layout=read(ROOT/'assets/sand_layout.json')
    if layout['model_sha256']!=sha(ROOT/'rtl/as_material.v'):raise SystemExit('Sand model/seed mismatch')
    test_logs={t['test']:t.get('log','') for t in validation['tests']}
    sand=re.search(r'SEED_SAND_COLLAPSE grains=(\d+) below_old_floor=(\d+) deepest_row=(\d+) changed_cells=(\d+)',test_logs['seed_sand'])
    hp=re.search(r'OVERHEAD_HP_PASS pixels=(\d+) scenarios=(\d+)',test_logs['overhead_hp'])
    granular=re.search(r'GRANULAR_PILE grains=(\d+) width=(\d+) height=(\d+) stable=(\d+)',test_logs['granular'])
    pour=re.search(r'POUR_PASS grains=(\d+) width=(\d+) height=(\d+) stable=(\d+) conserved_updates=(\d+)',test_logs['pour'])
    liquids=re.search(r'LIQUID_BASIN grains=(\d+) spill=(\d+) intact_updates=(\d+) opened_updates=(\d+)',test_logs['liquids'])
    viscosity=re.search(r'LIQUIDS_PASS conserved_updates=(\d+) viscosity_water_row_sum=(\d+) lava_row_sum=(\d+)',test_logs['liquids'])
    if not all([sand,hp,granular,pour,liquids,viscosity]):raise SystemExit('Measured fixture result missing')
    util=(stage/'build/reports/native/utilization.rpt').read_text();resources={}
    for label in ['Slice LUTs','Slice Registers','Block RAM Tile','DSPs']:
        m=re.search(r'\|\s*'+re.escape(label)+r'\s*\|\s*([0-9.]+)',util);resources[label]=float(m[1]) if m else None
    cdc_critical=bool(re.search(r'^CDC-\S+\s+Critical\s+[1-9]',(stage/'build/reports/native/cdc.rpt').read_text(),re.MULTILINE))
    if cdc_critical:raise SystemExit('CDC critical')
    state={
        'project':'Alien Sandbox / Minisys','version':VERSION,'date':CONFIG['date'],
        'architecture':'Standalone FPGA game logic, cellular simulation and VGA; PC keyboard events over UART',
        'part':'xc7a100tfgg484-1','vivado':'2023.2','board_tested':False,
        'project_to_open':'vivado/alien_sandbox.xpr',
        'bitstream':bit.relative_to(stage).as_posix(),'bitstream_bytes':bit.stat().st_size,
        'bitstream_sha256':sha(bit),'source_inputs_sha256':inputs,
        'art_source_sha256':art_manifest,'scene_word_bits':9,
        'rtl_groups_passed':len(validation['tests']),'native':native,'resources':resources,
        'controller_host_check':controller,
        'synthesized_cache_check':synth_cache,
        'liquid_model':{'lava_units':int(liquids[1]),'spill_after_bank_mining':int(liquids[2]),
                        'intact_basin_updates':int(liquids[3]),'opened_bank_updates':int(liquids[4]),
                        'conserved_updates':int(viscosity[1]),'water_row_sum_after12':int(viscosity[2]),'lava_row_sum_after12':int(viscosity[3]),
                        'lava_active_updates_per_eight':2,'phase_pair_complete':True,
                        'surface_output_pixels':4096,'renderer_motion':motion},
        'initial_sand':{'grains':412,'columns':[min(c for r,c in layout['cells']),max(c for r,c in layout['cells'])],
                        'surface_rows':[min(r for r,c in layout['cells']),max(r for r,c in layout['cells'])],
                        'stable_real_world_updates':128,'collapse_real_world_updates':96,
                        'grains_below_mined_floor':int(sand[2]),'deepest_collapse_row':int(sand[3]),
                        'conservation_checked_every_commit':True},
        'sand_physics':{'model':'local granular CA with fractional gravity, dissipative rolling and wider slope support',
                        'state_bits_per_sand_cell':4,'neighbourhood_reads_per_block':14,
                        'column_collapse':{'grains':int(granular[1]),'width':int(granular[2]),'height':int(granular[3]),'stable_updates':int(granular[4])},
                        'pour':{'grains':int(pour[1]),'width':int(pour[2]),'height':int(pour[3]),'stable_updates':int(pour[4]),'conserved_updates':int(pour[5])},
                        'sand_surface_output_pixels':256,'initial_layout_model_sha256':layout['model_sha256']},
        'overhead_health':{'native_size':[28,6],'fill_pixels':24,'tracks_actor':True,
                          'low_health_threshold':30,'damage_flash_frames':12,
                          'output_pixel_checks':int(hp[1]),'scenarios':int(hp[2]),
                          'frame_reference_overlay_pixels':sum(c['native_reference'].get('overhead_hp_pixels',0) for c in captures)},
        'environment_rules':{'contact_samples':56,'lava_damage':8,'fire_damage':3,'damage_cooldown_logic_ticks':6,
                             'head_submersion_extra_oxygen':True,'sealed_corner_tunneling':False,'horizontal_quench':True},
        'known_v06_issue':{'foreground_cache_mismatch_reproduced':True,'new_synthesized_cache_check_passed':True,
                          'photo':'references/board_v06_foreground_missing.jpg','physical_v07_retest':'pending'},
        'native_lut_count_basis':'Logical LUT primitives; physical Slice LUT usage is in resources and utilization.rpt',
        'cdc_critical':cdc_critical,
        'scan_hz_design':60,'logic_and_material_hz_design':30,
        'physical_hz_measured':None,
        'world_grid':[CONFIG['world_width'],CONFIG['world_height']],
        'memory_bank_words':CONFIG['memory_bank_words'],'rom_mode':CONFIG['rom_mode'],
        'render_size':[640,480],'actor_frames':10,'actor_frame_size':[32,40],
        'render_effects':['native-resolution generated backdrop','live neighbourhood autotile','painted irregular stone',
                          'radial dithered light','animated material macro textures','ten native actor frames',
                          'native HUD icons and font shadows','actor-anchored overhead health bar'],
        'row_cache':{'banks':4,'cells_per_row':160,'cell_bits':4,'prime_cycles':960},
        'pipeline_stages':CONFIG['pipeline_stages'],'palette_entries':CONFIG['palette_entries'],
        'material_cycles_even':33*(CONFIG['world_width']//2)*(CONFIG['world_height']//2),
        'material_cycles_odd':33*(CONFIG['world_width']//2+1)*(CONFIG['world_height']//2+1),
        'init_cycles':CONFIG['world_width']*CONFIG['world_height']*2,
        'vblank_cycles':36000,'init_vblank_margin':36000-CONFIG['world_width']*CONFIG['world_height']*2,
        'init_plus_cache_nominal_margin':36000-CONFIG['world_width']*CONFIG['world_height']*2-960,
        'board_acceptance':{'vga_scan_acceptance':'pending','rgb_color_steps':'pending',
                            'uart_115200_continuous_rx':'pending','tap_12_screen_pixels':'pending',
                            'grounded_base_refill':'pending','human_playthrough':'pending',
                            'foreground_terrain_visible':'pending','walkable_edge_readability':'pending',
                            'lava_and_fire_damage':'pending','sand_cascade_and_water_spread':'pending',
                            'settled_initial_sand':'pending','overhead_health_tracking':'pending'},
        'type_c_presence':'2017 Type-C layout confirmed; Windows COM26 identified; new bitstream operation pending',
        'previous_board_evidence':{'version':'0.4','evidence':'User photograph shows ESCAPE COMPLETE and FUEL 8/8; does not verify this new bitstream'},
        'remaining':['Physical JTAG/VGA/UART/audio acceptance','Human level playthrough and balancing',
                     'On-board keyboard and Bank35 voltage verification','Art/animation refinement',
                     'More levels and persistent game saves (additional storage required)']}

    del state['rtl_groups_passed']
    state.pop('known_v06_issue',None);state.pop('previous_board_evidence',None)
    state['cache_regression_scope']='Explicit RAM reads retained; supplied netlist replay covers cache only'
    state.update({'verification':validation,'verification_groups':validation['test_counts'],
                  'full_frame_reference_pixels':sum(c['native_reference']['pixels'] for c in captures),
                  'full_frame_excluded_pixels':0,'whole_soc_formal':False,'code_coverage_measured':False,
                  'text_formal_and_structural':formal,'reference_mutation_guard':guard,'runtime_dependency_check':runtime,
                  'cache_offline_replay':replay,'relocated_clean_rebuild':relocation,
                  'uart':{'baud':115200,'rx_pin':'Y19','tx_pin':'V18','reply':'received-byte echo','gameplay_ack':False,'physically_verified':False},
                  'hold_uncertainty_ns':0.100,'package_role':'source','measurements_template':'board_measurements.template.json'})
    state.update({'controller_executable':executable,'smoke_profile':{'passed':True,'seconds':smoke['wall_seconds'],'groups':smoke['test_counts']},
        'visual_review':visual_review,'acceptance_log_tools':acceptance_tools,'recorded_core_replay':controller_replay,
        'flash_boot':{'status':'out_of_scope_user_reported_no_available_flash','physically_confirmed':False,'mcs_generated':False},
        'mission_rules':{'restart_play_pause':'double R within 15 logic ticks clears mission','terminal_retry':'single R restores player, world retained',
            'title_R':'ignored to prevent accidental erasure after retry','new_campaign':'double N or R after WIN',
            'bank_fuel':'E on base or unlocked relay; transfer from cargo','cargo_capacity':4,'bank_goal':8,
            'relay_unlock_bank':2,'relay_spawn':[156,92],'lava_unlock_bank':4,'lava_stroke_energy':8,
            'death_rescue_canister':True,'rescue_capacity':8,'death_penalty_points':100,'saved_fuel_retained_on_retry':True},
        'runtime_usb_observation':'build/reports/usb_observation_v019_final.jsonl',
        'physical_acceptance_verdict':'NOT_ACCEPTED: board audio/USB/VGA/latency/thermal tests still pending',
        'board_audio':audio_impl,'audio_demo':audio_demo,'extended_mission_stress':mission_stress,
        'relay_support':{'row':53,'columns':[74,85],'immutable':True}})
    state['historical_material_regression']={'seed':'assets/physics_seed.hex','sand':state.pop('initial_sand'),'liquid':state.pop('liquid_model')}
    state['levels']={'count':2,'background_count':1,'palette_variants':['shared_approved_palette'],'alarm_palette':True,
        'layout_names':['Terraced Cavern','Sunken Rift'],'identity_validation':level_identity,
        'geometry_module':'rtl/as_level_geometry.v','layout_recolor':False,
        'contracts':read(ROOT/'assets/mission_layouts.json'),'rom_initialization':seed_init}
    state['initial_sand']={'per_level':436,'a_upper_heap':412,'b_lower_sand_bed':412,'supported_arch':24,'actual_two_seed_test':'dive_world',
        'historical_heap_fixture':'historical_material_regression.sand'}
    state['mission_rules'].update({'dive_1_bank_target':4,'starter_blue_cells':16,'deep_blue_seams':[8,8],
        'builder_front_logical_y_offset':6,'single_press_stroke_cells':[3,4],'tool_power_costs':[1,2,8,4,4,8],
        'cargo_native_pixels_per_tick':[6,5,4],'middle_speed_implementation':'alternating 4/6 native pixels',
        'jump_height_unchanged':True,'salvage_location':'scanned last safe foothold, then scanned camp/base, otherwise protected base locker',
        'evacuation_seconds':90,'evacuation_oxygen_per_second':2,'evacuation_retry_seconds':90,
        'pressure_line_after_60_seconds':99,'physical_lava_vents':True,'refill_resets_evacuation':False,
        'score':'max(0,1000+BANK*100+ORE*2+KILLS*50-seconds-deaths*100)',
        'grade_thresholds':{'S':1300,'A':950,'B':0},'badges':['six_actual_tools','no_death','at_most_480_seconds'],
        'best_per_layout':'volatile FPGA registers; survives new mission, not reset/power loss',
        'first_play_target_seconds':[480,720],'human_duration_verified':False})
    state['runtime_cycle_budgets']={'action':1600,'physics':420000,'restart':36000,'max_counters_implemented':True}
    state['board_acceptance'].update({k:'pending' for k in ['two_layout_playthrough','water_bridge_gate','sand_support_side_route','fire_spread_shortcut',
        'cargo_speed_jump','single_stroke_feedback','evacuation_deadline_flood','rank_badges_best','first_run_8_to_12_minutes']})
    state['remaining']=['Physical board audio/VGA/UART/latency/thermal acceptance','Human first-run timing and balancing','Bank35 board-input voltage verification']
    restart_result=re.search(r'RESTART_MAX cycles=(\d+) overrun=(\d+)',test_logs['capture'])
    if not restart_result or int(restart_result[1])>=36000 or int(restart_result[2]):raise SystemExit('Restart cycle budget evidence missing or failed')
    state['restart_cycle_budget']={'measured_rtl_cycles':int(restart_result[1]),'budget':36000,'physical_measurement':False}
    state['chinese_rom_implemented_check']=help_init
    state['controlled_scene_fixture_check']=scene_fixtures;state['flow_recheck_history']=flow_history
    state['native_seed_initialization']=seed_native
    state['material_stability']=physics_idle;state['enemies']=enemies;state['continuous_core_captures']=core_motion
    state['rock_support']=read(ROOT/'assets/rock_support.json');state['normal_input_rockfall']=rockfall
    state['board_acceptance'].update({k:'pending' for k in ['idle_material_stability','unsupported_rockfall','visible_crawlers','lava_tactical_use']})
    state['player_manual']={'path':'游戏说明书.pdf','verification':manual}
    state['supply_recovery_route']=supply_route
    state['automated_playtest']=playtest;state['joint_game_material_pressure']=joint_pressure;state['host_fault_pressure']=host_pressure
    state['type_c_presence']='User previously used FTDI 0403:6010 / COM26. See current read-only USB log; no live serial/JTAG was opened.'
    state['board_acceptance'].update({'uart_echo_link':'pending','input_to_vga_latency':'pending','long_run':'pending','power_thermal':'pending','bank35_voltage':'pending','configuration_voltage':'pending',
                                     'terminal_controls_locked':'pending','serial_disconnect_recovery':'pending'})
    state['board_acceptance'].update({'buzzer_audibility':'pending','buzzer_mute_pause_reset':'pending','bank16_voltage':'pending',
        'cargo_bank_transfer':'pending','relay_retry_rescue':'pending','lava_tool_unlock_energy':'pending'})
    state['user_report_v011']={'source':'User screenshot and normal-play disconnect report on 2026-11-26',
                              'host_error':'ClearCommError failed / PermissionError 13 / WinError 5',
                              'terminal_issue_reproduced_in_rtl':'P on lethal-contact clock overrides LOSE in v0.11',
                              'usb_driver_physical_root_cause':'unconfirmed; v0.12 logs device identity on error'}
    state.pop('user_report_v011',None)
    import shutil
    shutil.copytree(stage/'build/reports/native',ROOT/'build/reports/native',dirs_exist_ok=True)
    (ROOT/state['bitstream']).parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(bit,ROOT/state['bitstream'])
    shutil.copy2(ROOT/executable['exe_path'],ROOT/'AlienSandboxController.exe')
    acceptance={'version':VERSION,'offline_verification':{'passed':True,'groups':validation['test_counts'],
        'full_frame_pixels':state['full_frame_reference_pixels'],'controller_exe_without_python_path':True,
        'source_matches_bitstream':True,'native':native,'restart_cycle_budget':state['restart_cycle_budget']},
        'physical_verification':{'passed':False,'status':'blocked_or_unmeasured','pending':state['board_acceptance'],
        'reason':'No completed board audio/30-minute input/2-hour/VGA/latency/thermal acceptance; read-only enumeration is not operational evidence'},
        'flash_boot':state['flash_boot'],'overall_product_acceptance':'NOT_ACCEPTED_UNTIL_PHYSICAL_TESTS_PASS'}
    (ROOT/'ACCEPTANCE.json').write_text(json.dumps(acceptance,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for dest in [ROOT/'PROJECT_STATE.json',stage/'PROJECT_STATE.json']:
        dest.write_text(json.dumps({k:v for k,v in state.items() if k!='verification'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'SOURCE_INPUTS.json').write_text(json.dumps(inputs,indent=2)+'\n')
    # Keep this local build convenient to open; exports below are curated.
    for name in ['README.md','START_HERE.md','CHANGELOG.md','LICENSE','THIRD_PARTY_NOTICES.md','OPEN_PROJECT.cmd','START_CONTROLLER.cmd']:
        import shutil
        shutil.copy2(ROOT/name,stage/name)
    outputs=export(ROOT,stage,state,a.vivado)
    result={'version':VERSION,'passed':True,'source_and_native_match':True,'board_tested':False,'bundles':outputs}
    (ROOT/'build/package_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2));print('ALIEN_SANDBOX_RELEASE_PASS')
if __name__=='__main__':main()
