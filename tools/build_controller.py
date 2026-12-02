"""Build and exercise the Windows one-file controller without opening hardware."""
from pathlib import Path
import hashlib,importlib.metadata,json,math,os,struct,subprocess,sys,wave
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    # Original low-volume eight-second ambient loop. No FPGA-event audio claim.
    audio=ROOT/'assets/bgm.wav';rate=22050
    notes=[164.81,196,220,246.94,220,196,146.83,164.81]
    with wave.open(str(audio),'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE','not compressed'))
        data=bytearray()
        for i in range(rate*8):
            phase=i%rate/rate;env=min(1,phase*10)*min(1,(1-phase)*8)
            f=notes[i//rate];sample=(math.sin(2*math.pi*f*i/rate)+.25*math.sin(2*math.pi*f*2*i/rate))*env*.07
            data.extend(struct.pack('<h',round(sample*32767)))
        wav.writeframes(data)
    out=ROOT/'build/controller_bin';work=ROOT/'build/controller_work';spec=ROOT/'build/controller_spec'
    flags=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed',
      '--name','AlienSandboxController','--paths',str(ROOT/'tools'),'--copy-metadata','pyserial',
      '--add-data',str(audio)+';assets','--distpath',str(out),'--workpath',str(work),'--specpath',str(spec),str(ROOT/'tools/controller.py')]
    reports=ROOT/'build/reports';reports.mkdir(parents=True,exist_ok=True)
    with (reports/'controller_exe_build.log').open('w',encoding='utf-8') as log:
        subprocess.run(flags,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    exe=out/'AlienSandboxController.exe'
    env=os.environ.copy();env['PATH']=str(Path(os.environ['SystemRoot'])/'System32');env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
    probes={}
    for option in ['self-test','ui-self-test']:
        path=reports/('exe_'+option+'.json')
        before=set((out/'controller_logs').glob('*.jsonl')) if (out/'controller_logs').exists() else set()
        subprocess.run([str(exe),'--'+option,'--report',str(path)],cwd=ROOT/'build',env=env,check=True,timeout=60)
        actual=json.loads(path.read_text(encoding='utf-8'));assert actual['frozen'] and actual['hardware_opened'] is False
        if option=='ui-self-test':
            logs=set((out/'controller_logs').glob('*.jsonl'))-before;assert len(logs)==1
            events=[json.loads(line) for line in next(iter(logs)).read_text(encoding='utf-8').splitlines()]
            registered=any(e['event']=='usb_monitor_started' and e.get('registered') for e in events)
            assert registered and not any(e['event'] in ('connected','tx') for e in events)
            actual.update(usb_notifications_registered=True,serial_open_attempts=0)
        probes[option]=actual
    sources=['tools/controller.py','tools/controller_support.py','tools/build_controller.py','assets/bgm.wav','START_CONTROLLER.cmd','scripts/start_controller.ps1']
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,'hardware_opened':False,
      'python_removed_from_child_path':True,'pyinstaller':importlib.metadata.version('pyinstaller'),
      'exe_path':exe.relative_to(ROOT).as_posix(),'exe_sha256':sha(exe),'exe_bytes':exe.stat().st_size,'probes':probes,
      'source_sha256':{p:sha(ROOT/p) for p in sources},'scope':'Same-machine standalone EXE/Tk tests; other lab PCs not yet tested'}
    (reports/'controller_exe_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False));print('CONTROLLER_EXE_PASS')
if __name__=='__main__':main()
