"""Independent native-pixel geometry for the relay beacon and rescue canister."""
def mission_index(x,y,state):
    stats=state.get('run_stats',0);bank=(stats>>4)&15
    relay=bool(stats&(1<<53));amount=0 if stats&(1<<150) else (stats>>49)&15
    result=None
    if 314<=x<326 and 214<=y<226:
        result=108 if bank<2 else 30 if relay else 123
        if bank>=2 and (x in (319,320) or y in (219,220)):result=127
    if x in (319,320) and 226<=y<242:result=110
    if 308<=x<333 and 242<=y<244:result=110
    cx=max(6,min(633,((stats>>32)&511)*2+8))
    top=max(46,min(430,((stats>>41)&255)*2+44))
    if amount and cx-5<=x<=cx+5 and top<=y<top+14:
        if y>=top+3:
            result=(127 if state['ticks']&8 else 126) if x in (cx-5,cx+5) or y in (top+3,top+13) else 119
            if x==cx and top+6<=y<=top+10:result=126
        elif cx-2<=x<=cx+2:result=127
    return result
