"""Prepare explicit renderer fixtures from game-action and world-flow evidence."""
import json,shutil

FIELDS=[('px',9),('py',8),('facing',1),('oxygen',7),('energy',7),('health',7),('ore',8),
        ('fuel',4),('tool',3),('mode',3),('aim',2),('notice',7),('pose',3),('ticks',32),('ready',1),('hurt',4),('run_stats',160),('enemies',64)]
NAMES=['fixture_paused','fixture_failed','fixture_won','fixture_hurt','fixture_mined','fixture_spill','fixture_low','fixture_loading','fixture_relay','fixture_recovery','fixture_evac','fixture_dig','fixture_variant','fixture_badges','fixture_map_a','fixture_map_b','fixture_ship_cargo','fixture_refilled','fixture_crawlers','fixture_enemy_hit','fixture_lava_kill']

def prepare(root):
    r=root/'build/reports';base=json.loads((r/'fixture_mined_state.json').read_text())
    states={n:json.loads((r/(n+'_state.json')).read_text()) for n in NAMES[:5]+NAMES[8:14]}
    for name in ['fixture_ship_cargo','fixture_refilled','fixture_crawlers','fixture_enemy_hit','fixture_lava_kill']:states[name]=json.loads((r/(name+'_state.json')).read_text())
    states['fixture_hurt']['hurt']=11
    # A relocated fluid snapshot must not inherit a hit at the miner's old
    # position. Its full-cargo pulse is deliberately in the visible phase.
    spill_stats=base['run_stats'] & ~((7<<116)|(1<<134))
    states['fixture_spill']={**base,'px':200,'py':175,'health':100,'mode':1,'ticks':200,'fuel':4,
                             'pose':0,'notice':0,'hurt':0,'run_stats':spill_stats}
    shutil.copy2(r/'liquids_open192.hex',r/'fixture_spill_world.hex')
    states['fixture_low']={**base,'oxygen':18,'energy':12,'health':24,'mode':1,'ticks':16,'notice':90,'fuel':4,'tool':5,'hurt':0,'run_stats':(4<<4)|(1<<54)}
    states['fixture_loading']={**base,'mode':5,'health':100,'hurt':0}
    for n in NAMES[6:8]:shutil.copy2(root/'assets/world.hex',r/(n+'_world.hex'))
    for bit,name,seed in [(0,'fixture_map_a','world.hex'),(1,'fixture_map_b','level2.hex')]:
        states[name]={**base,'px':40,'py':26,'facing':1,'mode':1,'aim':0,'ticks':0,'notice':0,
                      'health':100,'hurt':0,'oxygen':100,'energy':100,'ore':0,'fuel':0,'tool':0,'pose':0,'ready':1,'run_stats':bit<<72}
        shutil.copy2(root/'assets'/seed,r/(name+'_world.hex'))
    words=[]
    for name in NAMES:
        state=states[name];packed=0
        for key,width in FIELDS:
            value=state.get(key,0);assert 0<=value<2**width,(key,value)
            packed=(packed<<width)|value
        words.append(f'{packed:083x}\n')
    (r/'visual_states.hex').write_text(''.join(words))
    return NAMES
