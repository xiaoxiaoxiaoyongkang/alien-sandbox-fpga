"""Prepare an ASCII build tree and run Vivado without opening any hardware."""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'project.json').read_text(encoding='utf-8'))
DEFAULT=Path(CONFIG['build_stage']) if CONFIG.get('build_stage') else (ROOT if str(ROOT).isascii() else None)

def prepare(stage):
    stage=stage.resolve()
    marker=stage/'.alien_sandbox_build_root'
    if not str(stage).isascii():raise SystemExit('Use an ASCII path for the Vivado build tree')
    if stage.exists() and any(stage.iterdir()) and not marker.exists():
        raise SystemExit(f'Refusing to reuse an unrelated directory: {stage}')
    in_place=(stage==ROOT and marker.exists())
    if not in_place and (stage==ROOT or ROOT in stage.parents):
        raise SystemExit('Choose a separate ASCII build folder')
    stage.mkdir(parents=True,exist_ok=True)
    marker.write_text(str(ROOT),encoding='utf-8')
    subprocess.run([sys.executable,str(ROOT/'tools/make_assets.py')],cwd=ROOT,check=True)
    for directory in ([] if in_place else ['rtl','assets','constraints','scripts','docs','tools','tests','references','art','vendor']):
        source=ROOT/directory
        if source.exists():shutil.copytree(source,stage/directory,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.vvp'))
    for name in ([] if in_place else ['README.md','AGENTS.md','requirements.txt','requirements-runtime.lock','PROJECT_STATE.json','VERSION','project.json']):
        if (ROOT/name).exists():shutil.copy2(ROOT/name,stage/name)
    inputs=[p for folder in ['rtl','assets','constraints'] for p in (stage/folder).rglob('*') if p.is_file() and p.suffix in ('.v','.sv','.vh','.hex','.xdc')]
    cfg=json.loads((stage/'project.json').read_text(encoding='utf-8'))
    limits=cfg.get('limits',{'bram':80,'lut':16000,'dsp':240})
    (stage/'scripts/budget.tcl').write_text('\n'.join('set AS_'+k.upper()+'_LIMIT '+str(v) for k,v in limits.items())+'\n',encoding='ascii')
    (stage/'build_inputs.json').write_text(json.dumps({p.relative_to(stage).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(inputs)},indent=2),encoding='utf-8')
    (ROOT/'build').mkdir(parents=True,exist_ok=True)
    (ROOT/'build/local_build.json').write_text(json.dumps({'stage':stage.as_posix()}),encoding='utf-8')
    return stage

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--stage',type=Path,default=DEFAULT)
    ap.add_argument('--prepare-only',action='store_true')
    ap.add_argument('--create-only',action='store_true')
    ap.add_argument('--vivado',default='D:/vivado/2023.2/bin/vivado.bat')
    args=ap.parse_args()
    if args.stage is None:ap.error('Non-ASCII source path: pass an ASCII --stage, for example C:/fpga_build/alien_sandbox')
    stage=prepare(args.stage)
    print('BUILD_TREE:',stage,flush=True)
    if args.prepare_only:return
    action='create' if args.create_only else 'build'
    cmd=[args.vivado,'-mode','batch','-source','scripts/create_project.tcl','-tclargs',action]
    subprocess.run(cmd,cwd=stage,check=True)

if __name__=='__main__':main()
