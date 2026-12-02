"""Offline release recheck and repeatable stress. Never opens COM or JTAG.

Use --snapshot build/board_recheck_current.json. The snapshot points to an
extracted, manifest-verified source ZIP, keeping release inputs untouched.
"""
from pathlib import Path
import argparse, concurrent.futures, hashlib, importlib, json, os, re
import subprocess, sys, time, zipfile

ROOT = Path(__file__).resolve().parents[1]
NAMES = ['input_safety','campaign','ui_pages','input_replay','uart_echo','text_bounds',
    'game_evidence','game_terminal','material','banked_memory','scene_cache','world',
    'flow','liquids','granular','pour','seed_sand','uart','uart_line','game',
    'environment','game_stress','top_reset','hud','overhead_hp','render_fx','liquid_surface']
IVERILOG = 'D:/iverilog/bin/iverilog.exe'
VVP = 'D:/iverilog/bin/vvp.exe'

def read(path): return json.loads(path.read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    temp.replace(path)

def immutable(source, meta):
    assert all(sha(source/n)==d for n,d in meta['source_inputs_sha256'].items()), 'Release inputs changed'

def regression(source, output, meta):
    sys.path.insert(0, str(source/'tools'))
    checks = importlib.import_module('check')
    started = time.monotonic()
    immutable(source, meta)
    # Keep the existing assertions, simulation watchdogs and host budgets.
    subprocess.run([sys.executable, str(source/'tools/check_controller.py')], cwd=source, check=True)
    subprocess.run([sys.executable, str(source/'tools/make_assets.py')], cwd=source, check=True)
    assets = checks.asset_contract()
    immutable(source, meta)
    from liquid_reference import write_cases
    write_cases(source)
    (source/'build/reports/replay_trace.hex').write_text('00000000000065\n00000000000070\nffffffffffffff\n', encoding='ascii')
    # The prior 4-worker run starved flow's 420s host budget. Run it alone.
    results = [checks.run_one('flow', IVERILOG, VVP)]
    print('RECHECK flow', results[-1]['passed'], results[-1].get('seconds'), flush=True)
    save(output/'flow_complete.json', results[-1])
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures = {pool.submit(checks.run_one, n, IVERILOG, VVP):n for n in NAMES if n!='flow'}
        futures[pool.submit(checks.run_one, 'capture', IVERILOG, VVP)] = 'capture'
        for future in concurrent.futures.as_completed(futures):
            result = future.result();results.append(result)
            print('RECHECK', result['test'], result['passed'], result.get('seconds'), flush=True)
            save(output/'regression_progress.json', {'tests':results})
    from prepare_visual_states import prepare
    prepare(source)
    results.append(checks.run_one('visual_frames', IVERILOG, VVP))
    print('RECHECK visual_frames', results[-1]['passed'], results[-1].get('seconds'), flush=True)
    captures = checks.decode_captures()
    from check_reference_guard import check
    guard = check(source)
    immutable(source, meta)
    result = {'passed':all(r['passed'] for r in results), 'tests':results,
        'functional_groups':27, 'capture_groups':2, 'captures':captures,
        'reference_mutation_guard':guard, 'assets':assets,
        'seconds':round(time.monotonic()-started,3), 'hardware_opened':False}
    assert {r['test'] for r in results}==set(NAMES)|{'capture','visual_frames'}
    save(output/'regression.json', result)
    assert result['passed'], 'Repeated RTL regression failed'
    print('REPEATED_RTL_PASS groups=29', flush=True)

def replacement(text, old, new):
    assert text.count(old)==1, ('Unexpected fixture revision', old)
    return text.replace(old, new, 1)

def compile_bench(source, output, name, text, module, top=False):
    bench = output/(name+'.sv');bench.write_text(text, encoding='utf-8')
    binary = output/(name+'.vvp')
    rtl = [p.relative_to(source).as_posix() for p in sorted((source/'rtl').glob('*.v'))
           if top or p.name!='as_minisys_top.v']
    run = subprocess.run([IVERILOG,'-g2012','-Wall','-I','rtl','-s',module,
        '-o',str(binary),*rtl,str(bench)], cwd=source, capture_output=True, text=True)
    (output/(name+'_compile.log')).write_text(run.stdout+run.stderr, encoding='utf-8')
    assert run.returncode==0, ('Stress compilation failed', name)
    return binary, sha(bench)

def run_stress(source, output, name, binary, expected, arguments=(), timeout=1800):
    started = time.monotonic()
    try:
        run = subprocess.run([VVP,str(binary),*arguments], cwd=source, capture_output=True,
                             text=True, timeout=timeout)
        log = run.stdout+run.stderr
        passed = run.returncode==0 and expected in run.stdout
    except subprocess.TimeoutExpired as error:
        log = (error.stdout or b'').decode(errors='replace')+'\nHOST_TIMEOUT\n';passed=False
    (output/(name+'.log')).write_text(log, encoding='utf-8')
    result = {'test':name,'passed':passed,'seconds':round(time.monotonic()-started,3),
        'log':str(output/(name+'.log')),'output':log[-2000:]}
    save(output/(name+'.json'), result)
    print('PRESSURE', name, passed, result['seconds'], flush=True)
    return result

UART_BENCH = r'''`timescale 1ns/1ps
module tb_wire_stress;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,rx=1;wire[7:0] data,received;wire valid,received_valid,tx;
 wire[15:0] input_errors,output_errors,dropped;
 as_uart_rx input_uart(clk,rst,rx,data,valid,input_errors);
 as_uart_echo echo_uart(clk,rst,data,valid,tx,dropped);
 as_uart_rx output_uart(clk,rst,tx,received,received_valid,output_errors);
 integer n,i,k,expected=0,decoded=0,bad,phase=0,glitches=0;
 reg[7:0] value;
 always @(negedge clk)if(!rst && phase==1)begin
  if(valid)begin
   if(data!==decoded[7:0])$fatal(1,"input byte order %0d got %h",decoded,data);
   decoded=decoded+1;
  end
  if(received_valid)begin
   if(received!==expected[7:0])$fatal(1,"echo byte order %0d got %h",expected,received);
   expected=expected+1;
  end
  if(^({tx,input_errors,output_errors,dropped})===1'bx)$fatal(1,"UART unknown state");
 end
 always @(negedge clk)if(!rst && (phase==2 || phase==3))begin
  if(valid || received_valid)$fatal(1,"false start or invalid stop produced a byte");
 end
 task bit_value(input reg level,input integer clocks);begin
  rx=level;repeat(clocks)@(negedge clk);
 end endtask
 task byte_value(input[7:0] b,input integer clocks,input reg stop_level);begin
  bit_value(0,clocks);
  for(k=0;k<8;k=k+1)bit_value(b[k],clocks);
  bit_value(stop_level,clocks);
 end endtask
 initial begin
  repeat(4)@(negedge clk);rst=0;phase=1;
  // Nearly saturated full RX->FIFO->TX->RX path, 64K bytes/all values.
  // Input is slightly slower than output: FIFO growth is not hidden by drops.
  for(n=0;n<65536;n=n+1)begin
   byte_value(n[7:0],220+(n%3),1);
   if(n%4096==0)$display("WIRE_PROGRESS bytes=%0d",n);
  end
  rx=1;repeat(5000)@(negedge clk);
  if(decoded!=65536 || expected!=65536 || dropped!=0 || input_errors!=0 || output_errors!=0)
   $fatal(1,"wire continuity decoded=%0d echoed=%0d dropped=%0d errors=%0d/%0d",decoded,expected,dropped,input_errors,output_errors);
  phase=2;
  // False start shorter than half a bit must not create a byte or an error.
  for(i=0;i<256;i=i+1)begin bit_value(0,40+i%40);bit_value(1,500);glitches=glitches+1;end
  if(input_errors!=0 || dropped!=0)$fatal(1,"start glitch became frame");
  bad=input_errors;phase=3;
  for(i=0;i<256;i=i+1)begin byte_value(8'h55,219,0);bit_value(1,500);end
  if(input_errors-bad!=256)$fatal(1,"framing error accounting %0d",input_errors-bad);
  // Reset mid-frame then require the next clean byte to synchronize.
  phase=0;byte_value(8'h21,219,1);rx=0;repeat(600)@(negedge clk);
  rst=1;repeat(5)@(negedge clk);rx=1;rst=0;repeat(600)@(negedge clk);
  decoded=0;expected=0;phase=1;byte_value(0,219,1);rx=1;repeat(5000)@(negedge clk);
  if(decoded!=1 || expected!=1 || input_errors!=0 || output_errors!=0 || dropped!=0)$fatal(1,"reset recovery");
  $display("WIRE_STRESS_PASS bytes=65536 framing_errors=256 false_starts=256 reset_mid_frame=1 no_drops");$finish;
 end
 initial begin #2000000000;$fatal(1,"wire stress cycle watchdog");end
endmodule
'''

def pressure(source, output, meta):
    immutable(source, meta)
    original = (source/'tests/tb_game_stress.sv').read_text(encoding='utf-8')
    fuzz = replacement(original, 'integer i,n,steps=0,writes=0;',
        'integer i,n,steps=0,writes=0,iterations=100000,seed_arg,map_arg=0; integer modes[0:4];')
    fuzz = replacement(fuzz, 'for(i=0;i<20000;i=i+1)begin',
        '''if($value$plusargs("SEED=%h",seed_arg))rng=seed_arg;
        if($value$plusargs("MAP=%d",map_arg) && map_arg==1)$readmemh("assets/world.hex",ram);
        for(n=0;n<5;n=n+1)modes[n]=0;
        for(i=0;i<100000;i=i+1)begin''')
    fuzz = replacement(fuzz, 'steps=steps+1;', 'steps=steps+1;modes[mode]=modes[mode]+1;')
    fuzz = replacement(fuzz, '$display("GAME_STRESS_PASS steps=%0d edits=%0d bounded_progress",steps,writes);',
        '$display("GAME_STRESS_PASS steps=%0d edits=%0d seed=%h map=%0d modes=%0d,%0d,%0d,%0d,%0d bounded_progress",steps,writes,seed_arg,map_arg,modes[0],modes[1],modes[2],modes[3],modes[4]);')
    fuzz = replacement(fuzz, 'endmodule', 'initial begin #4000000000;$fatal(1,"extended game cycle watchdog");end\nendmodule')
    game_bin, game_hash = compile_bench(source, output, 'game_100k', fuzz, 'tb_game_stress')
    terminal = (source/'tests/tb_game_terminal.sv').read_text(encoding='utf-8')
    terminal = replacement(terminal, 'integer i,n,checks=0,writes=0;', 'integer i,n,checks=0,writes=0,repetition;')
    terminal = replacement(terminal, 'initial begin\n  fresh;', 'initial begin\n for(repetition=0;repetition<512;repetition=repetition+1)begin\n  fresh;')
    terminal = replacement(terminal, '$display("GAME_TERMINAL_PASS', 'end\n  $display("GAME_TERMINAL_PASS')
    terminal = replacement(terminal, '#20000000;', '#10240000000;')
    terminal_bin, terminal_hash = compile_bench(source, output, 'terminal_512', terminal, 'tb_game_terminal')
    reset = (source/'tests/tb_top_reset.sv').read_text(encoding='utf-8')
    reset = replacement(reset, 'reg reset=1;', 'reg reset=1;integer repetition;')
    reset = replacement(reset, 'reset=1;#1;', 'for(repetition=0;repetition<16;repetition=repetition+1)begin\n        reset=1;#1;')
    reset = replacement(reset, '$display("TOP_RESET_PASS', 'end\n        $display("TOP_RESET_PASS')
    reset = replacement(reset, '#8000000;', '#128000000;')
    reset_bin, reset_hash = compile_bench(source, output, 'reset_16', reset, 'tb_top_reset', True)
    uart_bin, uart_hash = compile_bench(source, output, 'uart_wire_64k', UART_BENCH, 'tb_wire_stress')
    # Do not contend with the baseline's short host deadline.
    wait_started = time.monotonic()
    while not (output/'flow_complete.json').exists():
        if time.monotonic()-wait_started>900:raise RuntimeError('Baseline flow did not finish')
        time.sleep(2)
    seeds = [0x5a17b00b,0x12345678,0xdeadbeef,0x13579bdf,0x2468ace1,0xabcdef01,0x31415927,0x76543210]
    jobs = [('game_'+format(seed,'08x'), game_bin, 'GAME_STRESS_PASS steps=100000',
             ('+SEED='+format(seed,'08x'),'+MAP='+str(index%2))) for index,seed in enumerate(seeds)]
    jobs += [('terminal_512',terminal_bin,'GAME_TERMINAL_PASS checks=4096',()),
             ('reset_16',reset_bin,'TOP_RESET_PASS',()),
             ('uart_wire_64k',uart_bin,'WIRE_STRESS_PASS bytes=65536',())]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda j:run_stress(source,output,*j), jobs))
    immutable(source, meta)
    result = {'passed':all(r['passed'] for r in results),'tests':results,
        'game_random_actions':800000,'random_seeds':[format(s,'08x') for s in seeds],
        'real_seed_static_map_runs':4,'synthetic_static_map_runs':4,
        'terminal_scenarios':4096,'cold_start':1,'external_reset_cycles':16,'pll_unlock_cycles':16,
        'uart_wire_bytes':65536,'uart_framing_errors_injected':256,'false_starts_injected':256,
        'generated_bench_sha256':{'game':game_hash,'terminal':terminal_hash,'reset':reset_hash,'uart':uart_hash},
        'scope':'RTL/module stress; game RAM fixtures do not run the material engine; clock/reset test uses a clock abstraction; no wall-time physical soak',
        'hardware_opened':False}
    save(output/'pressure.json', result)
    assert result['passed'], 'Stress fixture failed'

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--snapshot',type=Path,default=ROOT/'build/board_recheck_current.json')
    ap.add_argument('--phase',choices=['regression','pressure'],required=True)
    a=ap.parse_args();meta=read(a.snapshot);source=Path(meta['source'])
    output=Path(meta['work'])/'checks';output.mkdir(parents=True,exist_ok=True)
    result = {'phase':a.phase,'harness_sha256':sha(Path(__file__)),'hardware_opened':False}
    try:
        (regression if a.phase=='regression' else pressure)(source,output,meta)
        result['passed']=True
    except Exception as error:
        result.update(passed=False,error=repr(error));raise
    finally:save(output/(a.phase+'_status.json'), result)
if __name__=='__main__':main()
