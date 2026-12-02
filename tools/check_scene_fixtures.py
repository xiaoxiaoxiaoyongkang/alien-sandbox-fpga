"""Check declarations of the new, fully raster-checked controlled fixtures."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
def validate_enemies(states):
 def actors(name):
  value=states[name]['enemies'];assert isinstance(value,int) and 0<=value<1<<64
  return [value&0xffffffff,value>>32]
 def hp(actor):return (actor>>17)&3
 before=actors('fixture_crawlers');hit=actors('fixture_enemy_hit');dead=actors('fixture_lava_kill')
 assert all(actor&(1<<31) and actor&(1<<30) and hp(actor)==3 for actor in before),'No two visible live HP3 crawlers'
 assert all(actor&(1<<31) and actor&(1<<30) for actor in hit),'Hit crawler fixture omitted live visible actors'
 assert [hp(actor) for actor in hit]==[2,3] and (hit[0]>>22)&7,'Drill did not visibly reduce one crawler HP3 to HP2'
 assert all(actor&(1<<31) and not actor&(1<<30) and hp(actor)==0 and (actor>>22)&7 for actor in dead),'Lava kill lacks visible death actors'
 for name,alive,kills in [('fixture_crawlers',3,0),('fixture_enemy_hit',3,0),('fixture_lava_kill',0,2)]:
  state=states[name];stats=state['run_stats']
  assert state['mode']==1 and state['ready']==1 and state['controlled_fixture'] is True
  assert (stats>>154)&3==alive and (stats>>151)&7==kills,'Crawler HUD state differs from actor fixture'

def main():
 r=ROOT/'build/reports';v=json.loads((r/'validation.json').read_text(encoding='utf-8'))
 version=json.loads((ROOT/'project.json').read_text())['version']
 assert version=='0.19' and v['version']==version and v['passed']
 assert v['test_counts']=={'rtl_functional':42,'full_frame_capture':2,'total':44}
 captures={name:item for name,item in v['captures'].items() if isinstance(item,dict)}
 assert len(captures)==24 and sum(item['native_reference']['pixels'] for item in captures.values())==7372800
 assert all(item['native_reference']['pixels']==307200 and item['native_reference']['excluded_pixels']==0 and item['native_reference']['color_tolerance']==0 for item in captures.values())
 states={n:json.loads((r/(n+'_state.json')).read_text()) for n in ['fixture_spill','fixture_low','fixture_dig','fixture_variant','fixture_badges']}
 spill=states['fixture_spill']['run_stats'];dig=states['fixture_dig']['run_stats']
 assert not (spill>>116)&7 and not spill&(1<<134),'Relocated spill fixture retained a foreign mining hit'
 assert states['fixture_low']['oxygen']<=20,'No full-frame low-oxygen pulse'
 assert states['fixture_spill']['fuel']==4 and states['fixture_spill']['ticks']&8,'No full-frame full-cargo glow'
 assert (dig>>116)&7 and dig&(1<<134),'Actual dig fixture omitted committed feedback'
 assert states['fixture_variant']['run_stats']&(1<<72),'Second-layout palette missing'
 assert (states['fixture_badges']['run_stats']>>111)&7==7,'Full medal fixture missing'
 supply={n:json.loads((r/(n+'_state.json')).read_text()) for n in ['fixture_ship_cargo','fixture_refilled']}
 assert supply['fixture_ship_cargo']['fuel']==4 and ((supply['fixture_ship_cargo']['run_stats']>>4)&15)==0
 assert supply['fixture_refilled']['fuel']==0 and all(supply['fixture_refilled'][k]==100 for k in ['oxygen','energy','health'])
 enemy_names=['fixture_crawlers','fixture_enemy_hit','fixture_lava_kill']
 assert all(name in captures for name in enemy_names),'Missing crawler full-raster capture'
 enemies={name:json.loads((r/(name+'_state.json')).read_text()) for name in enemy_names}
 validate_enemies(enemies)
 files=['tests/tb_supply.sv','tools/check_scene_fixtures.py','tests/tb_visual_frames.sv','tests/tb_feedback.sv','tests/tb_sound_events.sv','tests/tb_enemies.sv','tools/prepare_visual_states.py','tools/enemy_reference.py','rtl/as_enemies.v','rtl/as_enemy_sprite.v','rtl/as_renderer.v','rtl/as_game_feedback.v']
 out={'version':version,'passed':True,
  'scope':'Controlled scene declarations plus existing independent full-raster results; not human gameplay',
  'frames':24,'pixels':7372800,'excluded_pixels':0,'color_tolerance':0,'cloned_transients_cleared':True,'low_oxygen_full_frame':True,
  'crawler_hp3_spawn':True,'crawler_hp2_drill_hit':True,'lava_two_kills_visible_death':True,'crawler_actual_frames':enemy_names,
  'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in files}}
 (r/'scene_fixture_validation.json').write_text(json.dumps(out,indent=2)+'\n');print('SCENE_FIXTURE_PASS')
if __name__=='__main__':main()
