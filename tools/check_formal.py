"""Structural checks for the new UI/UART modules and a text-boundary SAT proof.
This is not a formal proof or code-coverage measurement of the whole game.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,time
ROOT=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--yosys',default=shutil.which('yowasp-yosys') or str(ROOT/'.verification_env/Scripts/yowasp-yosys.exe'))
    args=ap.parse_args();r=ROOT/'build/reports';r.mkdir(parents=True,exist_ok=True);start=time.monotonic()
    jobs=[('structural_lint',['-p','read_verilog -sv -Irtl rtl/as_text_layout.v rtl/as_ui_text.v rtl/as_uart_tx.v rtl/as_uart_echo.v rtl/as_audio.v rtl/as_sound_events.v rtl/as_mission_markers.v rtl/as_game_feedback.v; hierarchy -check; proc; opt; check -assert']),
          ('text_formal',['-s','formal/text_bounds.ys'])]
    for name,argv in jobs:
        run=subprocess.run([args.yosys,*argv],cwd=ROOT,capture_output=True,text=True,check=True,timeout=120)
        (r/(name+'.log')).write_text(run.stdout+run.stderr)
        if name=='text_formal' and 'SAT proof finished - no model found: SUCCESS!' not in run.stdout:raise SystemExit('Text proof did not complete')
    files=['rtl/as_text_layout.v','rtl/as_ui_text.v','rtl/as_ui_layout.vh','rtl/as_uart_tx.v','rtl/as_uart_echo.v','rtl/as_audio.v','rtl/as_sound_events.v','rtl/as_mission_markers.v','rtl/as_game_feedback.v','formal/text_bounds.v','formal/text_bounds.ys','tools/check_formal.py']
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,
            'scope':'Structural check of UI/UART/audio/marker modules; combinational proof of bounded text spans for every input',
            'whole_soc_formal':False,'code_coverage_measured':False,'seconds':round(time.monotonic()-start,3),
            'source_sha256':{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files}}
    (r/'formal_validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
