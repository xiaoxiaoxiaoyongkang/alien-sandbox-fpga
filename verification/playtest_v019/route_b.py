"""Input-only new B mission: left lava, upper-right ore, two escape choices."""
from pathlib import Path
import argparse,json
from play_client import call,overview,WORK

def step(n,keys):
    s=call('step',n=n,keys=keys)
    assert s['mode']!=3,('natural death',s)
    return s
def snap(name):
    s=call('map',name=name);overview(name,s)
    print(name,{k:s[k] for k in ['px','py','ore','fuel','bank','health','energy','mode']},flush=True)
    return s
def main():
    p=argparse.ArgumentParser();p.add_argument('--fire',action='store_true');a=p.parse_args()
    call('new',layout=1,escape_branch='fire' if a.fire else 'pond');call('key',keys='e')
    for n,k in [(10,'d'),(4,'dj'),(6,'kj'),(1,'a'),(1,'xkj'),(1,'wa'),(16,'a'),(3,'xe'),
                (16,'d'),(40,'x'),(6,'wd'),(13,'d'),(2,'xe')]:s=step(n,k)
    assert s['bank']==4 and s['relay'];snap('route_B_bank4')
    s=step(13,'a');call('key',keys='x')
    for _ in range(20):
        if s['py']>=124:break
        s=step(1,'x')
    for _ in range(10):
        if s['py']<=124:break
        s=step(1,'xw')
    while s['px']>90:s=step(1,'a')
    call('key',keys='x3f')
    for _ in range(12):step(1,'j');s=step(1,'a');call('key',keys='x')
    call('key',keys='1f')
    for _ in range(24):
        s=step(1,'aj')
        if s['ore']==24:break
    assert s['ore']==24 and s['fuel']==2;snap('route_B_water_mined')
    for _ in range(160):
        if s['px']>=151:break
        s=step(1,'wd')
    s=step(24,'xe');assert s['bank']==6 and s['energy']==100;snap('route_B_bank6')
    for n,k in [(8,'d'),(4,'xw'),(15,'dfj'),(5,'dfj'),(8,'wdfj'),(12,'x'),(3,'dfj')]:s=step(n,k)
    assert s['ore']==32 and s['fuel']==2;snap('route_B_sand_mined')
    for _ in range(100):
        if s['px']<=156:break
        s=step(1,'wafj')
    s=step(24,'xe');assert s['bank']==8 and s['evac'];snap('route_B_evac')
    step(8,'d');s=step(4,'xw')
    if a.fire:
        s=step(7,'d')
        for n,k in [(1,'x1kj'),(1,'d'),(1,'xkj'),(1,'a'),(1,'xkj'),(1,'a'),(1,'xkj'),(1,'d'),(30,'x'),(1,'4kj'),(40,'x')]:s=step(n,k)
        assert s['py']>=172,s
        snap('route_B_fire_open')
        for _ in range(40):
            if s['px']>=260:break
            s=step(1,'d')
    else:
        step(15,'dfj');step(5,'dfj')
        for _ in range(60):
            if s['px']>=274:break
            s=step(1,'wdfj')
        for _ in range(10):
            if s['px']>=284:break
            s=step(1,'d')
        s=step(40,'x');assert s['py']==152,s
        snap('route_B_flooded_shaft')
        for n,k in [(1,'1kj'),(1,'a'),(1,'xkj'),(1,'a'),(1,'xkj'),(1,'d'),(30,'x')]:s=step(n,k)
        assert s['py']>=172,s
        for _ in range(20):
            if s['px']<=260:break
            s=step(1,'a')
    s=step(1,'xe');assert s['mode']==2 and s['bank']==8 and s['ore']==32 and s['deaths']==0,s
    snap('route_B_fire_won' if a.fire else 'route_B_won')
    (WORK/('route_B_fire_validation.json' if a.fire else 'route_B_validation.json')).write_text(
        json.dumps({'version':'0.19','passed':True,'layout':1,'branch':'fire' if a.fire else 'pond','input_only':True,'state':s},indent=2)+'\n')
    print('RIFT_FULL_MISSION_PASS','fire' if a.fire else 'pond',flush=True)
if __name__=='__main__':main()
