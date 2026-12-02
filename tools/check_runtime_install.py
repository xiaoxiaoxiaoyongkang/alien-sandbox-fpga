"""Test offline runtime setup in an isolated environment without opening COM."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess
ROOT=Path(__file__).resolve().parents[1]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--probe',type=Path,required=True);a=ap.parse_args();p=a.probe.resolve()
    if p.exists():raise SystemExit('Use a fresh isolated runtime probe path')
    p.mkdir(parents=True);(p/'scripts').mkdir();(p/'tools').mkdir()
    for name in ['scripts/start_controller.ps1','tools/controller.py','tools/controller_support.py','requirements-runtime.lock','START_CONTROLLER.cmd']:shutil.copy2(ROOT/name,p/name)
    shutil.copytree(ROOT/'vendor/wheels',p/'vendor/wheels')
    subprocess.run(['python','-m','venv',str(p/'.runtime_env')],check=True)
    py=p/'.runtime_env/Scripts/python.exe'
    subprocess.run([str(py),'-c',"import importlib.util;assert importlib.util.find_spec('serial') is None"],check=True)
    run=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(p/'scripts/start_controller.ps1'),'-SelfTest'],capture_output=True,encoding='utf-8',errors='replace',check=True)
    report=ROOT/'build/reports';(report/'runtime_install.log').write_text(run.stdout+run.stderr)
    line=next(line for line in run.stdout.splitlines() if line.startswith('{'));actual=json.loads(line)
    assert actual['pyserial']=='3.5' and actual['hardware_opened'] is False
    files=['scripts/start_controller.ps1','tools/controller.py','tools/controller_support.py','requirements-runtime.lock','START_CONTROLLER.cmd']
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,
            'isolated_serial_missing_before':True,'installed_from_locked_offline_wheel':True,'pyserial':'3.5','hardware_opened':False,
            'source_sha256':{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files}}
    (report/'runtime_dependency_validation.json').write_text(json.dumps(result,indent=2));print(result)
if __name__=='__main__':main()
