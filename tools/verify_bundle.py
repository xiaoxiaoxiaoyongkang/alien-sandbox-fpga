"""Standard-library integrity check; no devices, dependencies or build tools."""
from pathlib import Path,PurePosixPath
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
def main():
    manifest=json.loads((ROOT/'BUNDLE_MANIFEST.json').read_text(encoding='utf-8'))
    for name,record in manifest.items():
        rel=PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts:raise SystemExit('Unsafe manifest path')
        p=ROOT/rel;raw=p.read_bytes()
        if len(raw)!=record['bytes'] or hashlib.sha256(raw).hexdigest()!=record['sha256']:raise SystemExit('Mismatch: '+name)
    state=json.loads((ROOT/'PROJECT_STATE.json').read_text(encoding='utf-8'))
    bit=ROOT/state['bitstream']
    if hashlib.sha256(bit.read_bytes()).hexdigest()!=state['bitstream_sha256']:raise SystemExit('Bitstream hash mismatch')
    print('BUNDLE_INTEGRITY_PASS',len(manifest),'files; role='+state['package_role']+'; physical board remains unverified')
if __name__=='__main__':main()
