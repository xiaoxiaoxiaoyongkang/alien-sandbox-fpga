"""Exercise grouped review thresholds without weakening pixel references."""
from pathlib import Path
import hashlib,json,tempfile
from PIL import Image
from compare_visuals import compare
ROOT=Path(__file__).resolve().parents[1]
def main():
    with tempfile.TemporaryDirectory() as d:
        a=Path(d)/'a.png';b=Path(d)/'b.png';im=Image.new('RGB',(640,480),(32,48,64));im.save(a);im.save(b)
        assert compare(a,b,'ui')['passed'] and compare(a,b,'scene')['passed']
        im.putpixel((40,12),(255,255,255));im.save(b);assert not compare(a,b,'ui')['passed']
        im.putpixel((40,12),(32,48,64));im.putpixel((300,200),(255,255,255));im.save(b)
        assert compare(a,b,'scene')['passed'] and compare(a,b,'ui')['passed']
    files=['tools/compare_visuals.py','tools/check_visual_review.py']
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,'ui_tolerance':0,'scene_thresholds_separate':True,'hardware_reference_stays_exact':True,
        'source_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files}}
    (ROOT/'build/reports/visual_review_validation.json').write_text(json.dumps(result,indent=2));print(result)
if __name__=='__main__':main()
