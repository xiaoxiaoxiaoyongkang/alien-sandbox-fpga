"""Collect completed offline checks into a dated, integrity-checked supplement."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import argparse,hashlib,json,re,shutil,time,zipfile

ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def copy(source,target):
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,default=ROOT/'build/board_recheck_current.json')
    parser.add_argument('--wait-seconds',type=int,default=7200)
    args=parser.parse_args();meta=read(args.snapshot)
    source=Path(meta['source']);work=Path(meta['work']);checks=work/'checks';rebuilt=Path(meta['rebuilt'])
    expected=[checks/'regression_status.json',checks/'pressure_status.json',checks/'host_pressure.json',
        checks/'uart_nominal_16k.json',source/'build/local_checks/synth_cache_replay_validation.json']
    started=time.monotonic()
    while True:
        present=[]
        for path in expected:
            if path.exists():
                try:data=read(path)
                except ValueError:continue
                assert data['passed'],('Offline check failed',str(path),data)
                present.append(path)
        if len(present)==len(expected):break
        if time.monotonic()-started>args.wait_seconds:raise TimeoutError('Checks incomplete; no PASS supplement generated')
        time.sleep(2)
    regression=read(checks/'regression.json');pressure=read(checks/'pressure.json');host=read(checks/'host_pressure.json')
    nominal=read(checks/'uart_nominal_16k.json');cache=read(expected[-1])
    native=read(rebuilt/'build/reports/native/summary.json')
    relocation=read(source/'build/reports/relocation_validation.json')
    rom=read(source/'build/reports/help_init_validation.json')
    state=read(ROOT/'PROJECT_STATE.json');delivery=read(ROOT/'build/delivery_validation.json')
    for name,digest in meta['source_inputs_sha256'].items():
        assert sha(ROOT/name)==sha(source/name)==sha(rebuilt/name)==digest,name
    assert all(sha(Path(b['bundle']))==b['sha256'] for b in delivery['bundles'])
    assert state['bitstream_sha256']==meta['bitstream_sha256']==sha(ROOT/state['bitstream'])
    assert native['setup_ns']>=0 and native['hold_ns']>=0 and native['serious_drc']==0 and native['resource_ok']
    assert native['bram_tiles']<=96 and native['dsp']==0
    assert relocation['passed'] and relocation['source_still_matches'] and relocation['bit_payload_identical']
    assert rom['passed'] and rom['bits_checked']==32768
    assert rom['routed_dcp_sha256']==sha(rebuilt/'build/reports/native/alien_sandbox_routed.dcp')
    sync=b'\xaa\x99\x55\x66'
    release_bit=(ROOT/state['bitstream']).read_bytes();new_bit=(rebuilt/state['bitstream']).read_bytes()
    assert release_bit[release_bit.index(sync):]==new_bit[new_bit.index(sync):]
    assert b'7a100tfgg484' in release_bit[:256],'Bitstream part header differs'
    route=(rebuilt/'build/reports/native/route.rpt').read_text()
    assert re.search(r'# of nets with routing errors\.+\s*:\s*0\b',route)
    timing=(rebuilt/'build/reports/native/timing.rpt').read_text()
    assert 'unconstrained_internal_endpoints (0)' in timing
    cdc=(rebuilt/'build/reports/native/cdc.rpt').read_text()
    assert not re.search(r'^CDC-\S+\s+(?:Warning|Critical(?: Warning)?)\s+[1-9]',cdc,re.MULTILINE)
    assert len(regression['tests'])==29 and all(t['passed'] for t in regression['tests'])
    frames={n:v for n,v in regression['captures'].items() if isinstance(v,dict)}
    assert len(frames)==11
    assert all(v['native_reference']['pixels']==307200 and v['native_reference']['excluded_pixels']==0 for v in frames.values())
    restart=re.search(r'RESTART_MAX cycles=(\d+) overrun=(\d+)',(source/'build/reports/capture.log').read_text())
    assert restart and int(restart[1])<36000 and int(restart[2])==0
    assert pressure['passed'] and pressure['game_random_actions']==800000 and nominal['passed'] and cache['passed']
    for phase in ['regression','pressure']:
        assert read(checks/(phase+'_status.json'))['harness_sha256']==sha(checks/('harness_'+phase+'.py'))
    assert host['source_sha256']['harness']==sha(checks/'harness_host.py')
    game_bins={}
    for result in pressure['tests']:
        if not result['test'].startswith('game_'):continue
        match=re.search(r'steps=(\d+) edits=(\d+) seed=(\w+) map=(\d+) modes=([\d,]+)',result['output'])
        assert match and int(match[1])==100000
        game_bins[result['test']]={'steps':int(match[1]),'edits':int(match[2]),'seed':match[3],
            'real_seed_static_map':bool(int(match[4])),'modes':list(map(int,match[5].split(',')))}
    report={'version':'0.13','checked_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),
        'verdict':'OFFLINE_PASS_READY_FOR_MANUAL_JTAG_TEST','passed':True,'hardware_opened':False,'board_tested':False,
        'bitstream':state['bitstream'],'bitstream_sha256':state['bitstream_sha256'],
        'source_inputs_sha256':meta['source_inputs_sha256'],'archive_checks':meta['archive_checks'],
        'fresh_native_rebuild':relocation,'chinese_rom_init':rom,'cache_netlist_replay':cache,
        'regression_groups':{'functional':27,'capture':2,'total':29},'regression':regression,
        'full_frame_pixels':3379200,'excluded_pixels':0,
        'restart_cycles':int(restart[1]),'restart_budget':36000,
        'pressure':pressure,'game_observed_bins':game_bins,'host_pressure':host,'nominal_uart_pressure':nominal,
        'windows_device_observation':read(checks/'pnp_observation.json'),
        'physical_acceptance':'NOT_ACCEPTED_UNTIL_PHYSICAL_TESTS_PASS','physical_items':state['board_acceptance'],
        'scope_limits':['Game fuzz uses isolated as_game and static RAM fixtures; complete material tests are separate',
            'Top reset stress abstracts the clock generator; frequency, electrical and thermal behavior remain unmeasured',
            'Host fault injection uses fake serial; it does not prove USB/FTDI enumeration or physical UART stability',
            'No whole-SoC formal proof or branch-coverage percentage; no human playthrough',
            'No Flash assumed available; manual JTAG only; no hardware was opened or programmed']}
    target=ROOT/'build/board_recheck_20261127'
    target.mkdir(parents=True,exist_ok=True)
    write(target/'REPORT.json',report);write(ROOT/'build/board_recheck_20261127.json',report)
    copy(args.snapshot,target/'snapshot.json')
    copy(ROOT/'build/delivery_validation.json',target/'inputs/delivery_validation.json')
    for path in checks.iterdir():
        if path.is_file() and path.suffix in ('.sv','.py','.json','.log'):copy(path,target/'pressure'/path.name)
    probe_dir=Path(host['exe_probe_directory'])
    for path in probe_dir.iterdir():copy(path,target/'exe_probes'/path.name)
    for name in ['board_stress.py','board_stress_host.py','prepare_board_recheck.py','finalize_board_recheck.py']:
        copy(ROOT/'tools'/name,target/'tools'/name)
    for test in regression['tests']:
        name=test['test'];copy(source/'tests'/('tb_'+name+'.sv'),target/'baseline_fixtures'/('tb_'+name+'.sv'))
        copy(source/'build/reports'/(name+'.log'),target/'regression_logs'/(name+'.log'))
    for name in frames:
        for suffix in ['_640x480.png','_state.json','_world.hex','.rgb12']:
            copy(source/'build/reports'/(name+suffix),target/'frames'/(name+suffix))
    for path in (rebuilt/'build/reports/native').iterdir():
        if path.is_file():copy(path,target/'native'/path.name)
    for name in ['relocation_build.log','help_init.log']:
        copy(source/'build/reports'/name,target/'native'/name)
    copy(source/'build/local_checks/synth_cache_replay.log',target/'native/cache_netlist_replay.log')
    copy(ROOT/state['bitstream'],target/'bitstream/released_v013.bit')
    copy(rebuilt/state['bitstream'],target/'native/rebuilt_v013.bit')
    copy(source/'build/reports/synth_cache/cache_netlist.v',target/'native/cache_netlist.v')
    text=f'''# v0.13 下板前复核与压力测试（2026-11-27）

结论：离线门禁通过，可继续手动JTAG下板测试；实机产品验收仍未通过。本轮没有打开COM/JTAG、下载或写Flash，没有更改游戏RTL、素材和原交付ZIP。

| 检查 | 本轮结果 | 证据范围 |
|---|---|---|
| 交付完整性 | 三份ZIP清单/哈希、当前源码/位流一致 | 文件检查 |
| 干净重建 | 配置payload与交付位流逐字节一致 | 从交付source ZIP解出，未复用runs/DCP |
| 资源/时序 | BRAM {native['bram_tiles']}/135，DSP 0；setup +{native['setup_ns']:.3f}ns，hold +{native['hold_ns']:.3f}ns；DRC 0 | Vivado 2023.2 |
| 完整回归 | 27功能+2捕获组；11帧3,379,200像素，零排除 | 实际RTL；包含真实种子沙液体守恒与坍落 |
| 随机操作 | 8个种子×100,000，共800,000次 | as_game与静态RAM；4次真实种子地图 |
| 终局压力 | 512轮，共4,096个场景 | 失败/胜利所有游戏键冻结、危险与暂停竞争、重开 |
| 复位压力 | 16次外部复位、16次PLL失锁恢复 | 顶层RTL，时钟宏用抽象模型 |
| UART线级回路 | 65,536字节慢侧变化+16,384字节默认219拍位周期，零丢字节 | RX→FIFO→TX→RX；两组分别检验256坏停止位、256假起始与帧中复位 |
| 控制器故障注入 | 1,000次连接，正常阶段514,921字节一致；10次EXE独立启动 | 假串口，Python从子进程PATH移除 |
| 中文ROM/缓存 | 新DCP全部32,768位INIT一致；缓存网表532,480像素复算 | 局部实现检查，不是整机等价性 |
| 重开预算 | {int(restart[1])}/36,000拍，无超限 | 集成core实际RTL |

bitstream/released_v013.bit是原交付文件；native/rebuilt_v013.bit是本次干净重建证明，二者配置payload相同，文件头构建时间可不同。原位流SHA256：{state['bitstream_sha256']}。

scope_limits、随机操作实际模式计数、全部日志和各输入哈希见REPORT.json。随机测试没有命中的模式不算覆盖；终局由独立定向压力覆盖。注入故障产生的lost是预期结果，正常阶段另核对完整字节流。

## 实机仍须完成

按原下板包docs/BOARD_ACCEPTANCE.md进行30分钟正常按键/完整TX-RX日志、拔线停止与重连、薄墙、失败/暂停/胜利重开、端到端VGA延迟及2小时温度测试。USB枚举消失的线缆/供电/端口/驱动根因仍未确定。没有实测数据不能把这些项目填成通过。

## 复现

在原工作区准备Python验证依赖、Icarus Verilog及Vivado 2023.2，将本补充包tools中的脚本放入工程tools。完整源码/资产使用原source ZIP，不用本补充包替代。如在新解压的source目录复现，还需将原三份ZIP放入build目录，并把本补充包inputs/delivery_validation.json复制为build/delivery_validation.json。路径和输入清单以新生成snapshot为准。

1. `python tools/prepare_board_recheck.py --work F:/alien_verify_new --build`，使用全新ASCII目录，生成build/board_recheck_current.json并干净重建。
2. `python tools/board_stress.py --phase regression`。另开终端运行`python tools/board_stress.py --phase pressure`；压力阶段会等flow独占测试结束。全量是夜间测试，不是5分钟冒烟。
3. `python tools/board_stress_host.py`仅使用假串口和隐藏EXE自检。生成的SV也已随本包附上，编译时使用同版rtl，回归/压力两个Python脚本会保留所有断言及各自预算。

本次默认219拍UART补测的独立SV为pressure/uart_nominal_16k.sv；原65536字节SV为pressure/uart_wire_64k.sv。可在source根执行`iverilog -g2012 -s tb_wire_stress -o wire.vvp rtl/as_uart_rx.v rtl/as_uart_tx.v rtl/as_uart_echo.v pressure/uart_nominal_16k.sv`再运行`vvp wire.vvp`（先将pressure目录复制到source根）。
'''
    (target/'README.md').write_text(text,encoding='utf-8')
    doc=ROOT/'docs/BOARD_RECHECK_20261127.md';doc.write_text(text,encoding='utf-8')
    files=sorted(p for p in target.rglob('*') if p.is_file() and p.name!='BUNDLE_MANIFEST.json')
    manifest={p.relative_to(target).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in files}
    write(target/'BUNDLE_MANIFEST.json',manifest);files.append(target/'BUNDLE_MANIFEST.json')
    archive=target.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as bundle:
        for path in files:bundle.write(path,target.name+'/'+path.relative_to(target).as_posix())
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        for name,record in manifest.items():
            raw=bundle.read(target.name+'/'+name)
            assert len(raw)==record['bytes'] and hashlib.sha256(raw).hexdigest()==record['sha256']
    digest=sha(archive);archive.with_suffix('.zip.sha256').write_text(digest+'  '+archive.name+'\n',encoding='ascii')
    write(ROOT/'build/board_recheck_20261127_delivery.json',{'passed':True,'bundle':str(archive),'sha256':digest,
        'files':len(files),'report_sha256':sha(target/'REPORT.json'),'physical_board_tested':False})
    print('BOARD_RECHECK_OFFLINE_PASS',str(archive),digest,flush=True)
if __name__=='__main__':main()
