"""Require a different playable map, shared palette and exact initial renderer output."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
BASELINES={
 'tools/fixtures/world_v018.hex':'04947c80f6712925fc41cfe9f2526dcaffd595cff60fc5cbd4f9a7ea33287286',
 'tools/fixtures/level2_v018.hex':'ef4f18f1b45b2e3cd29fe240ea46105b6db0182d324055d36f75baf17343ae95'}
ADDED_ROCK={(78,65),(78,76),(79,65),(79,76)}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_layout_delta(a,b,old_a,old_b):
 assert all(len(vals)==16640 for vals in [a,b,old_a,old_b]),'Incomplete seed geometry'
 changes=[(i//160,i%160,old,new) for i,(old,new) in enumerate(zip(old_a,a)) if old!=new]
 structural=[(row,col,old,new) for row,col,old,new in changes if {old,new}!={0,3}]
 assert {(row,col) for row,col,old,new in structural}==ADDED_ROCK,'Unexpected A structural change'
 assert all(old==0 and new==1 for row,col,old,new in structural),'A support additions must replace air'
 sand=[(row,col,old,new) for row,col,old,new in changes if {old,new}=={0,3}]
 assert all(row<48 for row,col,old,new in sand),'Sand re-settle changed the supported deep arch'
 assert sum(old==3 for row,col,old,new in sand)==sum(new==3 for row,col,old,new in sand),'A sand re-settle lost mass'
 assert all(vals.count(3)==436 and vals.count(2)==32 for vals in [a,b,old_a,old_b]),'Finite sand/ore budget changed'
 assert b==old_b,'B low-nibble topology changed'
 return changes,sand

def main():
 r=ROOT/'build/reports';cfg=json.loads((ROOT/'project.json').read_text());v=json.loads((r/'validation.json').read_text())
 assert cfg['version']=='0.19' and v['passed'] and v['version']==cfg['version']
 assert v['test_counts']=={'rtl_functional':42,'full_frame_capture':2,'total':44}
 captures=[item for item in v['captures'].values() if isinstance(item,dict)]
 assert len(captures)==24 and sum(item['native_reference']['pixels'] for item in captures)==7372800
 assert all(item['native_reference']['pixels']==307200 and item['native_reference']['excluded_pixels']==0 and item['native_reference']['color_tolerance']==0 for item in captures)
 a=[int(x,16)&15 for x in (ROOT/'assets/world.hex').read_text().split()]
 b=[int(x,16)&15 for x in (ROOT/'assets/level2.hex').read_text().split()]
 for name,digest in BASELINES.items():assert sha(ROOT/name)==digest,'Frozen v0.18 baseline changed: '+name
 old_a,old_b=[[int(x,16)&15 for x in (ROOT/name).read_text().split()] for name in BASELINES]
 a_changes,sand_changes=validate_layout_delta(a,b,old_a,old_b)
 changed=sum(x!=y for x,y in zip(a,b));solid=lambda m:m in [1,2,3,6,9]
 collision=sum(solid(x)!=solid(y) for x,y in zip(a,b))
 assert changed>=4500 and collision>=3500 and a[-256:]==b[-256:]
 assert all(vals.count(2)==32 and vals.count(3)==436 for vals in [a,b])
 images=[]
 for label,seed in [('a','world.hex'),('b','level2.hex')]:
  name='fixture_map_'+label
  assert v['captures'][name]['native_reference']['pixels']==307200
  assert (r/(name+'_world.hex')).read_text().split()==(ROOT/'assets'/seed).read_text().split()
  state=json.loads((r/(name+'_state.json')).read_text());assert state['px']==40 and state['py']==26 and state['ticks']==0 and state['health']==100
  images.append(Image.open(r/(name+'_640x480.png')).convert('RGB'))
 for x in [130,200,260,320,380,440,500]:assert images[0].getpixel((x,56))==images[1].getpixel((x,56)),('whole-scene recolor',x)
 diff=sum(x!=y for x,y in zip(images[0].getdata(),images[1].getdata()))
 assert diff>40000,'New map is not visibly distinct'
 out=Image.new('RGB',(1280,504),'#111724');d=ImageDraw.Draw(out)
 for i,(name,im) in enumerate(zip(['A TERRACED CAVERN','B SUNKEN RIFT'],images)):
  out.paste(im,(640*i,24));d.text((640*i+8,7),name+' - actual RTL RGB / same palette',fill='white')
 out.save(r/'level_comparison.png')
 files=['tools/check_level_identity.py','tools/mission_layouts.py','tools/rock_support.py','rtl/as_material.v','rtl/as_level_geometry.v','rtl/as_level_layout.vh','rtl/as_game.v','rtl/as_renderer.v','assets/world.hex','assets/level2.hex','assets/sand_layout.json','assets/rock_support.json','assets/mission_layouts.json',*BASELINES]
 report={'version':cfg['version'],'passed':True,'hardware_opened':False,'map_names':['Terraced Cavern','Sunken Rift'],'changed_material_cells':changed,'changed_collision_cells':collision,'different_initial_pixels':diff,'a_preserved_from_v016':False,'a_structural_delta_validated':True,'a_added_rock_cells':[list(point) for point in sorted(ADDED_ROCK)],'a_low_nibble_changed_cells':len(a_changes),'a_sand_occupancy_changed_cells':len(sand_changes),'a_sand_quantity_preserved':True,'b_low_nibble_topology_preserved':True,'frozen_v018_sha256':BASELINES,'high_nibble_support_metadata_ignored_for_topology':True,'shared_background':True,'shared_palette':True,'matching_actor_and_tick':True,'actual_frames':['fixture_map_a','fixture_map_b'],'comparison_sha256':sha(r/'level_comparison.png'),'source_sha256':{n:sha(ROOT/n) for n in files},'scope':'Frozen v0.18 geometry comparison: exactly four A support cells, conserved upper sand re-settle, unchanged B topology; independently checked initial RTL frames. Full input missions and physical-board acceptance are separate gates.'}
 (r/'level_identity_validation.json').write_text(json.dumps(report,indent=2)+'\n');print('LEVEL_IDENTITY_VISUAL_PASS',report['changed_material_cells'],report['changed_collision_cells'],diff)
if __name__=='__main__':main()
