"""Inspect real core pin captures; distinguish occupancy, outline and color."""
from pathlib import Path
import hashlib,json,re
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'build/physics_v019';OUT=ROOT/'build/reports/core_motion'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def frames(folder):
 paths=sorted(folder.glob('frame_*.ppm'));return paths,[Image.open(p).convert('RGB') for p in paths]
def world(p):
 return [int(v,16)&15 for line in p.read_text().splitlines() if not line.startswith('//') for v in line.split()]
def ambient(ims,cells):
 coords=set()
 for d in range(8):coords.update([(154+(d>>1),192-d),(308-(d>>1),166-d),(106+(d>>1),344-d),(410-(d>>1),288-d),(572+(d>>1),256-d),(336-(d>>1),406-d)])
 coords={xy for xy in coords if cells[((xy[1]-32)//4)*160+xy[0]//4]==0}
 return {'selected_pixels':len(coords),'adjacent_frame_changed_pixels':sum(a.getpixel(xy)!=b.getpixel(xy) for a,b in zip(ims,ims[1:]) for xy in coords)}
def stability(ims,cells,palette):
 values=[list(im.getdata()) for im in ims]
 positions={m:[(r*4+32+v)*640+c*4+u for r in range(104) for c in range(160) if cells[r*160+c]==m for v in range(4) for u in range(4)] for m in [3,4,5]}
 result={}
 for m,key in [(3,'sand_texture'),(4,'water_outline'),(5,'lava_outline')]:
  colors=set(palette[85:92] if m==4 else palette[92:100])
  if m==3:changed=sum(a[i]!=b[i] for a,b in zip(values,values[1:]) for i in positions[m])
  else:changed=sum((a[i] in colors)!=(b[i] in colors) for a,b in zip(values,values[1:]) for i in positions[m])
  result[key]={'selected_pixels':len(positions[m]),'adjacent_frame_changed_pixels':changed}
 return result
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 log=(ROOT/'build/v019_core_capture_frozen.log').read_text(encoding='utf-8',errors='replace')
 assert len(re.findall('CORE_CAPTURE_PASS',log))==3
 rocklog=(ROOT/'build/v019_rock_capture_frozen.log').read_text(encoding='utf-8',errors='replace');assert rocklog.count('CORE_CAPTURE_PASS')==1
 palette=[tuple(((int(v,16)>>s)&15)*17 for s in (8,4,0)) for v in (ROOT/'assets/palette.hex').read_text().split()]
 baseline_paths,old=frames(P/'baseline_v018/capture_idle');assert len(old)==16
 # Baseline400 is the original, frozen observed world, not regenerated assets.
 base_world=P/'baseline_400.hex';assert base_world.exists()
 baseline=stability(old,world(base_world),palette)
 baseline['ambient_specks']=ambient(old,world(base_world))
 assert baseline['water_outline']['adjacent_frame_changed_pixels']+baseline['lava_outline']['adjacent_frame_changed_pixels']>0
 results={};all_paths=[]
 for label in ['A','B']:
  paths,ims=frames(P/('capture_idle_'+label));assert len(ims)==16
  measures=stability(ims,world(P/f'idle_v019/{label}_0400.hex'),palette)
  measures['ambient_specks']=ambient(ims,world(P/f'idle_v019/{label}_0400.hex'))
  assert all(x['adjacent_frame_changed_pixels']==0 for x in measures.values()),(label,measures)
  results[label]=measures;all_paths+=paths
  ims[0].save(OUT/f'idle_{label}.png')
  if label=='A':
   paired=[]
   for before,after in zip(old,ims):
    im=Image.new('RGB',(1280,504),'#101724');im.paste(before,(0,24));im.paste(after,(640,24));d=ImageDraw.Draw(im)
    d.text((8,7),'v0.18 actual core / frozen idle',fill='white');d.text((648,7),'v0.19 actual core / idle',fill='white');paired.append(im)
   paired[0].save(OUT/'idle_before_after.gif',save_all=True,append_images=paired[1:],duration=100,loop=0)
 paths,tactical=frames(P/'capture_tactical');assert len(tactical)==48;all_paths+=paths
 # Keep actual complete frames. Slow playback is labelled as a viewing aid.
 tactical[0].save(OUT/'tactical_before.png');tactical[-1].save(OUT/'tactical_after.png')
 tactical[0].save(OUT/'lava_crawler.gif',save_all=True,append_images=tactical[1:],duration=80,loop=0)
 paths,rocks=frames(P/'capture_rockfall');assert len(rocks)==64;all_paths+=paths
 rocks[0].save(OUT/'rock_before.png');rocks[-1].save(OUT/'rock_after.png')
 rocks[0].save(OUT/'unsupported_rock.gif',save_all=True,append_images=rocks[1:],duration=80,loop=0)
 inputs={p.relative_to(ROOT).as_posix():sha(p) for d in ['rtl','assets'] for p in (ROOT/d).rglob('*') if p.suffix in ('.v','.vh','.hex')}
 inputs.update({n:sha(ROOT/n) for n in ['tools/check_core_motion.py','verification/playtest_v019/core_capture.cpp','build/physics_v019/capture_current.sh','build/physics_v019/tactical_core_commands.txt','build/physics_v019/rock_core_commands.txt','verification/playtest_v019/rockfall_input.py']})
 report={'version':'0.19','passed':True,'hardware_opened':False,'input_only':True,'frames':144,'pixels':44236800,
         'source_sha256':inputs,'raw_frame_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in all_paths},
         'compiled_core_sha256':sha(P/'core_obj/Vas_core'),'baseline_v018':baseline,'baseline_raw_frame_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in baseline_paths},'current_idle':results,
         'output_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in OUT.iterdir() if p.is_file()},
         'baseline_sand_observation':'Selected sand occupancy/texture was stable in this window; ambient specks and real liquid/edge motion are separate sources.',
         'scope':'144 continuous whole-core RGB/HS/VS/DE captures, black blanking and307200px/frame asserted. Sand/outline stability checked on known material pixels; color animation is permitted. The separate24-frame independent reference covers every pixel. GIFs replay slowly; not measured board FPS.'}
 (ROOT/'build/reports/core_motion_validation.json').write_text(json.dumps(report,indent=2)+'\n')
 print('CORE_MOTION_PASS frames=144 pixels=44236800',results,flush=True)
if __name__=='__main__':main()
