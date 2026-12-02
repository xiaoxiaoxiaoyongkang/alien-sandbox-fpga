"""Prove that the frame checker rejects repeated instructions and HUD damage."""
from pathlib import Path
import hashlib,json
from reference_native import check_scene

def check(root):
    reports=root/'build/reports';rejected=[]
    for name in ['title','fixture_paused','fixture_failed']:
        pixels=[int(v,16) for v in (reports/(name+'.rgb12')).read_text().split()]
        # Add a second instruction directly below its legal 24-pixel span.
        mutated=pixels.copy()
        action_y=json.loads((root/'assets/ui_layout.json').read_text())['panel_action_y']
        for y in range(24):
            mutated[(action_y-32+y)*640+160:(action_y-32+y)*640+480]=pixels[(action_y+y)*640+160:(action_y+y)*640+480]
        try:check_scene(root,name,mutated)
        except ValueError:rejected.append(name)
        else:raise AssertionError('Repeated instruction was not detected: '+name)
    name='play';pixels=[int(v,16) for v in (reports/(name+'.rgb12')).read_text().split()]
    key=next(y*640+x for y in range(8,24) for x in range(32,128) if pixels[y*640+x]==0xfff)
    pixels[key]=0
    try:check_scene(root,name,pixels)
    except ValueError:pass
    else:raise AssertionError('HUD corruption was not detected')
    files=['tools/check_reference_guard.py','tools/reference_native.py','tools/ui_reference.py','assets/ui_layout.json']
    result={'version':json.loads((root/'project.json').read_text())['version'],'passed':True,
            'rejected_repeated_instructions':rejected,'rejected_hud_corruption':True,
            'source_sha256':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in files}}
    (reports/'reference_guard_validation.json').write_text(json.dumps(result,indent=2));return result

if __name__=='__main__':print(check(Path(__file__).resolve().parents[1]))
