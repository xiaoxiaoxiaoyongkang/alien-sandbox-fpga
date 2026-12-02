"""Compare an image against an explicitly selected golden group."""
from pathlib import Path
import argparse,json
from compare_visuals import compare
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('group');ap.add_argument('image',type=Path);ap.add_argument('--golden-root',type=Path,default=ROOT);ap.add_argument('--report',type=Path)
    a=ap.parse_args();groups=json.loads((a.golden_root/'tests/golden_groups.json').read_text())['groups']
    if a.group not in groups:ap.error('Unknown golden group; choose '+', '.join(groups))
    g=groups[a.group];r=compare(a.image,a.golden_root/g['image'],g['type'],g.get('mode','play'),g.get('mae_limit',.04),g.get('ssim_limit',.96))
    r['golden_group']=a.group
    if a.report:a.report.write_text(json.dumps(r,indent=2))
    print(json.dumps(r,indent=2));raise SystemExit(0 if r['passed'] else 1)
