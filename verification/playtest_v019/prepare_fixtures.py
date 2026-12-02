"""Restore published normal-key fixtures without replacing local QA results."""
from pathlib import Path
import hashlib,json,shutil

ROOT=Path(__file__).resolve().parents[2]
SOURCE=Path(__file__).resolve().parent/'fixtures'

def main():
    manifest=json.loads((SOURCE/'manifest.json').read_text(encoding='utf-8'))
    for name,digest in manifest.items():
        src=SOURCE/name;dst=ROOT/'build/playtest_v019'/name
        assert hashlib.sha256(src.read_bytes()).hexdigest()==digest,name
        if dst.exists():
            assert hashlib.sha256(dst.read_bytes()).hexdigest()==digest,('Existing local fixture differs; preserve it and use a fresh checkout',dst)
        else:
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dst)
    print('PLAYTEST_FIXTURES_READY',len(manifest),'input traces; no hardware opened')

if __name__=='__main__':main()
