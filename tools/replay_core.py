"""Drive a recorded host byte stream into the real core, without opening hardware."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess,sys
from controller_support import export_rtl,load_trace
ROOT=Path(__file__).resolve().parents[1]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('trace',type=Path);ap.add_argument('--max-ms',type=float,default=2000)
    ap.add_argument('--timeout',type=int,default=3600);ap.add_argument('--vcd',action='store_true')
    ap.add_argument('--iverilog',default='D:/iverilog/bin/iverilog.exe');ap.add_argument('--vvp',default='D:/iverilog/bin/vvp.exe');a=ap.parse_args()
    if not 0<=a.max_ms<=60000:ap.error('Choose a bounded trace fragment up to 60000ms')
    source_names=['tools/replay_core.py','tools/controller_support.py','tests/tb_input_replay.sv']
    source_names += [p.relative_to(ROOT).as_posix() for p in (ROOT/'rtl').rglob('*') if p.is_file()]
    source_names += [p.relative_to(ROOT).as_posix() for p in (ROOT/'assets').glob('*.hex')]
    before={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in source_names}
    out=ROOT/'build/replay_work';out.mkdir(parents=True,exist_ok=True)
    count=export_rtl(a.trace,out/'input.hex',a.max_ms)
    source=(ROOT/'tests/tb_input_replay.sv').read_text(encoding='utf-8')
    # Extend only the standalone replay watchdog to match the selected fragment.
    # The release test retains its short, deterministic cycle watchdog.
    source=source.replace('#120000000;',f'#{int((a.max_ms+100)*1e6)};')
    source=source.replace('always #20 clk=~clk','always #19.841 clk=~clk')
    source=source.replace('$display("INPUT_REPLAY_PASS', '$display("REPLAY_FINAL mode=%0d px=%0d py=%0d hp=%0d ore=%0d fuel=%0d",dut.mode,dut.px,dut.py,dut.health,dut.ore,dut.fuel);\n   $display("INPUT_REPLAY_PASS')
    if a.vcd:source=source.replace(' initial begin\n', ' initial begin $dumpfile("build/replay_work/game.vcd");$dumpvars(0,dut.game);end\n initial begin\n',1)
    bench=out/'tb_recording.sv';bench.write_text(source,encoding='utf-8');binary=out/'replay.vvp'
    rtl=[p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'rtl').glob('*.v')) if p.name!='as_minisys_top.v']
    subprocess.run([a.iverilog,'-g2012','-I','rtl','-s','tb_input_replay','-o',binary.relative_to(ROOT).as_posix(),*rtl,bench.relative_to(ROOT).as_posix()],cwd=ROOT,check=True)
    run=subprocess.run([a.vvp,binary.relative_to(ROOT).as_posix(),'+TRACE=build/replay_work/input.hex'],cwd=ROOT,capture_output=True,text=True,timeout=a.timeout,check=True)
    (out/'replay.log').write_text(run.stdout+run.stderr,encoding='utf-8')
    if 'INPUT_REPLAY_PASS' not in run.stdout:raise SystemExit('Replay did not finish')
    state=re.search(r'REPLAY_FINAL mode=(\d+) px=(\d+) py=(\d+) hp=(\d+) ore=(\d+) fuel=(\d+)',run.stdout)
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,'hardware_opened':False,'bytes':count,'max_host_ms':a.max_ms,
      'final':dict(zip(['mode','px','py','hp','ore','fuel'],map(int,state.groups()))),
      'scope':'Host timestamp fragment into real RTL core; no USB enumeration, physical arrival jitter, or exact frame-phase reproduction',
      'source_sha256':before}
    assert before=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in source_names},'Replay inputs changed'
    (out/'replay_validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
