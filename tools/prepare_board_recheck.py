"""Verify delivery manifests and extract a fresh offline verification copy."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, subprocess, sys, zipfile

ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text(encoding='utf-8'))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,required=True,help='New empty ASCII directory; no old runs will be reused')
    parser.add_argument('--metadata',type=Path,default=ROOT/'build/board_recheck_current.json')
    parser.add_argument('--delivery',type=Path,default=ROOT/'build/delivery_validation.json')
    parser.add_argument('--build',action='store_true',help='Also run a fresh Vivado build, without hardware access')
    args=parser.parse_args();work=args.work.resolve()
    if not str(work).isascii():parser.error('Vivado verification requires an ASCII work path')
    if work.exists() and any(work.iterdir()):parser.error('Work directory must be new or empty')
    delivery=read(args.delivery);assert delivery['passed']
    state=read(ROOT/'PROJECT_STATE.json')
    for name,digest in state['source_inputs_sha256'].items():assert sha(ROOT/name)==digest,name
    assert sha(ROOT/state['bitstream'])==state['bitstream_sha256']
    archive_checks=[];source_archive=None
    for bundle in delivery['bundles']:
        path=Path(bundle['bundle'])
        # After moving the checkout, prefer the local archive with the same hash.
        local=ROOT/'build'/path.name
        if local.exists():path=local
        assert sha(path)==bundle['sha256'],str(path)
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
            prefix=archive.namelist()[0].split('/')[0]
            manifest=json.loads(archive.read(prefix+'/BUNDLE_MANIFEST.json'))
            for member in archive.namelist():
                rel=PurePosixPath(member);assert not rel.is_absolute() and '..' not in rel.parts
            for name,record in manifest.items():
                raw=archive.read(prefix+'/'+name)
                assert len(raw)==record['bytes'] and hashlib.sha256(raw).hexdigest()==record['sha256'],name
        archive_checks.append({'role':bundle['role'],'sha256':bundle['sha256'],'files':len(manifest),'passed':True})
        if bundle['role']=='source':source_archive=path
    assert source_archive is not None
    work.mkdir(parents=True,exist_ok=True)
    (work/'.alien_sandbox_verification').write_text(str(ROOT),encoding='utf-8')
    with zipfile.ZipFile(source_archive) as archive:archive.extractall(work)
    source=next(work.glob('alien_sandbox_*_source'))
    assert read(source/'SOURCE_INPUTS.json')==state['source_inputs_sha256']
    meta={'version':state['version'],'workspace':str(ROOT),'work':str(work),'source':str(source),
        'rebuilt':str(work/'rebuilt'),'archive_checks':archive_checks,
        'source_inputs_sha256':state['source_inputs_sha256'],'bitstream_sha256':state['bitstream_sha256'],'hardware_opened':False}
    args.metadata.parent.mkdir(parents=True,exist_ok=True)
    args.metadata.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('VERIFICATION_COPY_READY',str(args.metadata),flush=True)
    if args.build:
        subprocess.run([sys.executable,str(source/'tools/check_relocation.py'),
            '--source',str(source),'--probe',meta['rebuilt']],cwd=source,check=True)
if __name__=='__main__':main()
