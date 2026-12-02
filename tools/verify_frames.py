"""Recheck supplied lossless PNGs and world/state snapshots without simulation."""
from pathlib import Path
import json
from PIL import Image
from reference_native import check_scene
ROOT=Path(__file__).resolve().parents[1]
def main():
    report=json.loads((ROOT/'build/reports/validation.json').read_text(encoding='utf-8'));total=0
    for name,capture in report['captures'].items():
        if not isinstance(capture,dict):continue
        im=Image.open(ROOT/capture['png']).convert('RGB');assert im.size==(640,480)
        rgb=list(im.getdata());assert all(c%17==0 for pixel in rgb for c in pixel)
        words=[(r//17<<8)|(g//17<<4)|(b//17) for r,g,b in rgb]
        result=check_scene(ROOT,name,words);total+=result['pixels'];print(name,result['pixels'],'zero excluded')
    print('FULL_FRAME_REPLAY_PASS',total)
if __name__=='__main__':main()
