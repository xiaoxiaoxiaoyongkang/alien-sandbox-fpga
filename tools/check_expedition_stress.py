"""Extended mission/rule stress in isolated benches. No COM/JTAG access."""
from pathlib import Path
import concurrent.futures,hashlib,json,re,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def replace(source,old,new):
    assert source.count(old)==1,old
    return source.replace(old,new,1)
def main():
    work=ROOT/'build/expedition_stress';work.mkdir(parents=True,exist_ok=True)
    inputs={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'rtl').rglob('*') if p.is_file()}
    for name in ['assets/world.hex','assets/level2.hex']:
        inputs[name]=sha(ROOT/name)
    for name in ['tests/tb_dive_rules.sv','tests/tb_expedition.sv','tests/tb_game_stress.sv','tools/check_expedition_stress.py']:
        inputs[name]=sha(ROOT/name)
    fixture=(ROOT/'tests/tb_expedition.sv').read_text(encoding='utf-8')
    fixture=replace(fixture,'integer i,n,checks=0,writes=0,before_writes,fd,mf;',
        'integer i,n,checks=0,writes=0,before_writes,fd,mf,repetition;')
    fixture=replace(fixture,'initial begin\n  fresh;', 'initial begin\n for(repetition=0;repetition<32;repetition=repetition+1)begin\n  fresh;')
    fixture=replace(fixture,'$display("EXPEDITION_PASS','end\n  $display("EXPEDITION_PASS')
    fixture=replace(fixture,'#30000000;', '#960000000;')
    fixture=replace(fixture,'save("fixture_relay");',';')
    fixture=replace(fixture,'save("fixture_recovery");',';')
    fuzz=(ROOT/'tests/tb_game_stress.sv').read_text(encoding='utf-8')
    fuzz=replace(fuzz,'integer i,n,steps=0,writes=0;', 'integer i,n,steps=0,writes=0,seed_arg;wire[159:0] stats;')
    fuzz=replace(fuzz,"activity,actor_pose, ,3'd0","activity,actor_pose,stats,3'd0")
    fuzz=replace(fuzz,'for(i=0;i<20000;i=i+1)begin',
        'if($value$plusargs("SEED=%h",seed_arg))rng=seed_arg;\n        $readmemh("assets/world.hex",ram);\n        for(i=0;i<100000;i=i+1)begin')
    fuzz=replace(fuzz,'28:send(8\'hff);', '28:case(rng[10:9])0:send("6");1:send("m");default:send(8\'hff);endcase\n                ')
    fuzz=replace(fuzz,'steps=steps+1;',
        'if(^stats===1\'bx || stats[7:4]>8 || stats[52:49]>8 || stats[71:65]>90)$fatal(1,"mission range/unknown");steps=steps+1;')
    fuzz=replace(fuzz,'endmodule','initial begin #4000000000;$fatal(1,"mission fuzz watchdog");end\nendmodule')
    dive=(ROOT/'tests/tb_dive_rules.sv').read_text()
    dive=dive.replace('starter,total,fd,mf,before_power;', 'starter,total,fd,mf,before_power,repetition;')
    dive=dive.replace(' initial begin\n', ' initial begin\n for(repetition=0;repetition<32;repetition=repetition+1)begin\n',1)
    dive=re.sub(r'save\("fixture_[a-z]+"\);',';',dive)
    # The source fixture already checks held W+D against the actual ceiling
    # before the positive water route in each real layout; retain it on repeat.
    assert 'water gate bypassed by ceiling jump' in dive
    # Exercise 60 consecutive real seconds at 30 logic ticks/sec. Refills are
    # controlled to isolate the timer from oxygen death; no clock acceleration.
    dive=dive.replace('dut.evac_seconds=30;#1;', 'dut.evac_seconds=90;dut.second_div=0;for(k=0;k<60;k=k+1)begin dut.oxygen=100;repeat(30)step;end if(stats[71:65]!=30)$fatal(1,"60-second cadence");#1;')
    dive=dive.replace('$display("DIVE_RULES_PASS', 'end\n  $display("DIVE_RULES_PASS')
    dive=dive.replace('#150000000;', '#4800000000;')
    binaries={};bench_hashes={}
    rtl=[p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'rtl').glob('*.v')) if p.name!='as_minisys_top.v']
    for name,text,module in [('dive_32',dive,'tb_dive_rules'),('expedition_32',fixture,'tb_expedition'),('mission_fuzz',fuzz,'tb_game_stress')]:
        bench=work/(name+'.sv');bench.write_text(text,encoding='utf-8');binary=work/(name+'.vvp')
        run=subprocess.run(['D:/iverilog/bin/iverilog.exe','-g2012','-I','rtl','-s',module,'-o',str(binary),*rtl,str(bench)],
                           cwd=ROOT,capture_output=True,encoding='utf-8',errors='replace')
        (work/(name+'_compile.log')).write_text(run.stdout+run.stderr,encoding='utf-8')
        assert run.returncode==0,('Stress compile failed',name)
        binaries[name]=binary;bench_hashes[name]=sha(bench)
    seeds=[0x1f123bb5,0xc001d00d,0x31415927,0x76543210]
    jobs=[('dive_32',binaries['dive_32'],(),'DIVE_RULES_PASS checks=480'),('expedition_32',binaries['expedition_32'],(),'EXPEDITION_PASS checks=384')]
    jobs += [('fuzz_'+format(s,'08x'),binaries['mission_fuzz'],('+SEED='+format(s,'08x'),),'GAME_STRESS_PASS steps=100000') for s in seeds]
    def run_one(job):
        name,binary,args,expected=job;started=time.monotonic()
        try:
            run=subprocess.run(['D:/iverilog/bin/vvp.exe',str(binary),*args],cwd=ROOT,capture_output=True,
                encoding='utf-8',errors='replace',timeout=1200)
            log=run.stdout+run.stderr;passed=run.returncode==0 and expected in run.stdout
        except subprocess.TimeoutExpired as error:
            log=str(error)+'\nHOST_TIMEOUT';passed=False
        (work/(name+'.log')).write_text(log,encoding='utf-8')
        result={'test':name,'passed':passed,'seconds':round(time.monotonic()-started,3),'output':log[-1500:]}
        print(name,passed,result['seconds'],flush=True);return result
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(run_one,jobs))
    assert all(sha(ROOT/n)==d for n,d in inputs.items()),'Stress inputs changed'
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':all(r['passed'] for r in results),
        'random_actions':400000,'random_seeds':[format(s,'08x') for s in seeds],'mission_scenarios':864,'three_dive_scenarios':480,'expedition_scenarios':384,
        'water_gate_without_tool_failed_both_layouts':True,'held_jump_cannot_hover_across_water_gate':True,
        'continuous_evacuation_seconds_checked_per_repetition':60,
        'tests':results,'bench_sha256':bench_hashes,'source_sha256':inputs,'hardware_opened':False,
        'scope':'Isolated as_game with real static seed RAM and controlled mission setups; no material engine, physical board or human balancing proof'}
    (ROOT/'build/reports/expedition_stress_validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    assert result['passed'],'Extended mission stress failed'
    print('EXPEDITION_STRESS_PASS',flush=True)
if __name__=='__main__':main()
