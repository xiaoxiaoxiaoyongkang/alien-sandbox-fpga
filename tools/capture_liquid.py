"""Capture eight real renderer time fixtures on the level's hot chamber.
This is isolated renderer evidence; world flow has separate RAM-engine tests.
"""
from pathlib import Path
import hashlib,json,subprocess
from PIL import Image
from liquid_reference import liquid_index

ROOT=Path(__file__).resolve().parents[1]
REPORTS=ROOT/'build/reports'

def main():
    sources=[str(p.relative_to(ROOT)) for p in sorted((ROOT/'rtl').glob('*.v')) if p.name!='as_minisys_top.v']
    subprocess.run(['D:/iverilog/bin/iverilog.exe','-g2012','-I','rtl','-s','tb_liquid_motion','-o',
                    'build/reports/liquid_motion.vvp',*sources,'tests/tb_liquid_motion.sv'],cwd=ROOT,check=True)
    run=subprocess.run(['D:/iverilog/bin/vvp.exe','build/reports/liquid_motion.vvp'],cwd=ROOT,capture_output=True,text=True,check=True,timeout=180)
    (REPORTS/'liquid_motion.log').write_text(run.stdout)
    def words(p):return [int(v,16) for v in p.read_text().split()]
    pixels=words(REPORTS/'liquid_motion.rgb12');world=words(ROOT/'assets/world.hex')
    pal=words(ROOT/'assets/palette.hex');bg=words(ROOT/'assets/background_native.hex');macro=words(ROOT/'assets/material_macro.hex')
    assert len(pixels)==8*160*64
    frames=[];checked=0
    def at(r,c):return world[r*160+c]&15 if 0<=r<104 and 0<=c<160 else 6
    for f in range(8):
        tick=f*8;data=pixels[f*10240:(f+1)*10240]
        for v in range(64):
            for u in range(160):
                x,y=u+256,v+384;r,c=(y-32)//4,x//4;mat=at(r,c)
                if mat not in (4,5):continue
                mask=sum((at(rr,cc)==mat)<<n for n,(rr,cc) in enumerate(((r-1,c),(r,c+1),(r+1,c),(r,c-1))))
                tex=macro[((tick>>2)&3)*1024+(y%32)*32+x%32]
                expected=pal[liquid_index(mat,mask,x,y,tick,tex,bg[(y-32)*640+x])]
                assert data[v*160+u]==expected,(f,x,y,hex(data[v*160+u]),hex(expected))
                checked+=1
        im=Image.new('RGB',(160,64));im.putdata([tuple(((p>>s)&15)*17 for s in (8,4,0)) for p in data])
        im.save(REPORTS/f'liquid_motion_{f}.png');frames.append(im)
    enlarged=[im.resize((480,192),Image.Resampling.NEAREST) for im in frames]
    enlarged[0].save(REPORTS/'liquid_motion.gif',save_all=True,append_images=enlarged[1:],duration=267,loop=0,optimize=False)
    changed=sum(a!=b for a,b in zip(pixels[:10240],pixels[10240:20480]))
    changed_visible=sum(a!=b for a,b in zip(pixels[:10240],pixels[20480:30720]));assert changed==0 and changed_visible>100
    inputs=['rtl/as_renderer.v','rtl/as_liquid_shader.v','assets/world.hex','assets/background_native.hex',
            'assets/palette.hex','assets/material_macro.hex','tests/tb_liquid_motion.sv','tools/liquid_reference.py']
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,
            'evidence_level':'Actual renderer output on fixed world/time fixtures; not full gameplay or board capture',
            'display_scale':3,'frames':8,'pixels':len(pixels),'liquid_reference_pixels':checked,'changed_pixels_first_pair':changed,'changed_pixels_at_16_ticks':changed_visible,'slow_cadence_checked':True,
            'source_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in inputs},'board_tested':False}
    result['gif_sha256']=hashlib.sha256((REPORTS/'liquid_motion.gif').read_bytes()).hexdigest()
    (REPORTS/'liquid_motion_validation.json').write_text(json.dumps(result,indent=2))
    print(run.stdout);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
