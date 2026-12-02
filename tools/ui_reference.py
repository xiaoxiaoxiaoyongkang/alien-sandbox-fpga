"""Independent bounded-string rasterization, including one-pixel shadows."""
def text_pixels(state,layout,font,help_bits=None):
    spans=[]
    def add(x,y,text,scale=2,columns=None):spans.append((x,y,text,scale,columns or len(text)))
    add(32,8,f"OXY {state['oxygen']:03d}%",columns=10)
    add(192,8,f"PWR {state['energy']:03d}%",columns=10)
    add(352,8,f"ORE {state['ore']:03d}",columns=10)
    stats=state.get('run_stats',0);saved=(stats>>4)&15;notice_kind=(stats>>54)&15;deposited=(stats>>58)&7;lost=(stats>>61)&7
    add(512,8,f"BANK {saved}/8",columns=10)
    if state['mode'] not in (2,3):
        add(228,454,['1 DRILL','2 SAND','3 WATER','4 FIRE','5 ROCK','6 LAVA'][min(5,state['tool'])],columns=8)
        add(324,454,f"YOU {state['health']:03d}",columns=8)
        add(420,454,['AIM FRONT F','AIM UP I','AIM DOWN K'][state['aim']],columns=12)
        add(576,454,f"C{state['fuel']}/4",columns=4)
    cause=(stats>>29)&7;seconds=(stats>>16)&8191;deaths=(stats>>8)&255
    notices={1:'CARGO FULL: E',2:f'STORED +{deposited} B{saved}/8',3:'RELAY ONLINE',4:'LAVA STOPS BUGS',5:'EVAC 90S SHIP E',6:'CAMP SAVED',7:'CARGO RECOVERED',8:'STORE 4 FOR LAVA',9:'SHIP: BANK8 ONLY',10:'STORE 2 FOR CAMP',11:'SUPPLIES FULL',12:'LAND ON BASE PAD',13:'BASE OR CAMP E',14:'BUGS! DRILL/LAVA',15:'BUG CLEARED +50'}
    if state['mode']==1 and (state['notice'] or stats&3):add(224,38,'FRAME BUDGET ERR' if stats&2 else 'R AGAIN TO RESET' if stats&1 else notices.get(notice_kind,'STORE 8 TO LEAVE'),columns=16)
    elif state['mode']==1 and stats&4:add(8,38,'M SOUND OFF',columns=12)
    if state['mode']==1:
        remaining=(stats>>65)&127
        letter='B' if stats&(1<<72) else 'A'
        if stats&(1<<64):hint=f'EVAC {remaining:03d}S SHIP E'
        elif state['notice'] and notice_kind==9:hint='GO BASE/CAMP E'
        elif state['notice'] and notice_kind in (2,3,4,6,11):hint='HP O2 PWR FULL'
        elif state['fuel']:hint='GO BASE: E STORE' if saved<4 else 'GO CAMP: E STORE'
        else:hint=f'{letter} DIVE1 STORE4' if saved<4 else 'B LEFT THEN UP' if letter=='B' else 'A DEEP ORE X2'
        add(224,62,hint,columns=16)
        if saved>=4:add(480,62,f"KILLS{(stats>>151)&7} BUGS{((stats>>154)&1)+((stats>>155)&1)}",columns=12)
        for left,top,label in [(32,116,'BASE E'),(280,248,'CAMP E'),(504,376,'SHIP E')]:add(left,top,label,columns=6)
    if state['mode'] in (0,4):add(224,108,f"L MAP {'B' if stats&(1<<72) else 'A'} BEST{(stats>>73)&65535:04d}",columns=16)
    if state['mode']!=1:
        mode=state['mode'];header={0:'B SUNKEN RIFT' if stats&(1<<72) else 'A TERRACED CAVE',2:'ESCAPE COMPLETE',3:'MISSION FAILED',4:'PAUSED'}.get(mode,'LOADING')
        action={0:'ENTER TO START',4:'P TO CONTINUE',3:'R TO RETRY',2:'R NEW MISSION'}.get(mode)
        add((640-len(header)*18)//2,layout['panel_header_y'],header,3)
        if action:add((640-len(action)*18)//2,layout['panel_action_y'],action,3)
        if mode in (2,3):
            cause_text='MISSION SUCCESS' if mode==2 else {1:'KILLED BY LAVA',2:'KILLED BY FIRE',3:'OUT OF OXYGEN',4:'DROWNED',5:'EVAC TIMEOUT',6:'CRAWLER ATTACK'}.get(cause,'MISSION ENDED')
            score=max(0,1000+saved*100+state['ore']*2+((stats>>151)&7)*50-seconds-deaths*100)
            for top,text in [(136,cause_text),(176,f'TIME {seconds:04d}S'),(208,f'DEATHS {deaths:03d}'),(240,f"ORE {state['ore']:03d}"),(272,f"BANK {saved}/8"),(288,f"KILLS {(stats>>151)&7} +50 EACH"),(312,f"SCORE {score:04d} R {['B','A','S'][min(2,(stats>>114)&3)]}")]:add(224,top,text,columns=16)
            if mode==3:add(224,344,f'BASE LOCKER {(stats>>49)&15}' if stats&(1<<150) else f'DROP {lost} SAVED {saved}',columns=16)
            if mode==2:
                add(224,344,f'BEST {(stats>>73)&65535:04d}',columns=16)
                add(224,368,'BADGES '+('T' if stats&(1<<111) else '-')+' '+('D' if stats&(1<<112) else '-')+' '+('8' if stats&(1<<113) else '-'),columns=16)
    ink={};shadow=set()
    for left,top,text,scale,columns in spans:
        for n,ch in enumerate(text[:columns]):
            if ch==' ':continue
            for row in range(8):
                bits=font[(ord(ch)&127)*8+row]&31
                for col in range(5):
                    if not bits&(1<<(4-col)):continue
                    for dy in range(scale):
                        for dx in range(scale):
                            x=left+(n*6+col)*scale+dx;y=top+row*scale+dy;color=127
                            if state['energy']<20 and 240<=x<288 and 8<=y<24:color=119 if state['ticks']&16 else 126
                            if state['health']<=30 and 324<=x<408 and 454<=y<470:color=119 if state['ticks']&16 else 126
                            if 0<=x<640 and 0<=y<480:ink[y*640+x]=color
                            if x+1<left+columns*6*scale and y+1<top+8*scale and x+1<640 and y+1<480:
                                shadow.add((y+1)*640+x+1)
    if state['mode'] in (0,4) and help_bits is not None:
        for y in range(128):
            for x in range(256):
                if help_bits[y*256+x]:
                    for dy in range(2):
                        for dx in range(2):ink[(128+y*2+dy)*640+64+x*2+dx]=127
    return ink,shadow

def overlay_index(x,y,state,layout,atlas,ink,shadow):
    """None preserves the scene; numbers overwrite it in the defined order."""
    s=state;index=None;scene=32<=y<448;mode=s['mode'];ticks=s['ticks'];aim=s['aim']
    facing=s['facing'];px=s['px'];py=s['py'];hurt=bool(s['hurt'] and s['hurt']&2)
    cx=0
    cy=(py+(33 if aim==2 else 12 if aim==1 else 23))*2
    if y<32:
        index=110 if y==31 else 0
        if x in (159,319,479) and 3<y<28:index=110
        if 27<=y<29 and 8<=x<108 and x<8+s['oxygen']:index=123 if s['oxygen']>30 else 119
        slot=min(3,max(0,(x-8)//160));hx=8+160*slot
        if 6<=y<22 and hx<=x<hx+16:
            obj=atlas[16256+slot*256+(y-6)*16+x-hx]
            if obj:index=obj
    if y>=448:index=110 if y==448 else 0
    if mode not in (2,3) and 450<=y<=477 and 8<=x<224:
        slot=min(5,max(0,(x//2-4)//18));sx=8+36*slot;index=0
        if y in (450,477) or x in (sx,sx+33):index=123 if slot==s['tool'] else 110
        elif 452<=y<476 and sx+8<=x<sx+32:
            obj=atlas[12800+slot*576+(y-452)*24+x-sx-8]
            if obj:index=108 if slot==5 and (s.get('run_stats',0)>>4)&15<4 else obj
    a,b,c,d=layout['panel']
    if mode!=1 and a<=x<=c and b<=y<=d:index=110 if x in (a,c) or y in (b,d) else 0
    if mode==1 and (s['notice'] or s.get('run_stats',0)&3) and 216<=x<424 and 34<=y<56:index=0
    key=y*640+x
    if not world_label_window(x,y,mode):
        if key in shadow:index=108
        if key in ink:index=ink[key]
    bx=max(0,min(612,px*2-6));by=max(34,min(440,py*2+20));width=min(100,s['health'])*24//100
    covered_by_panel=mode!=1 and a<=x<=c and b<=y<=d
    if scene and mode in (1,3,4) and not covered_by_panel and bx<=x<bx+28 and by<=y<by+6:
        dx,dy=x-bx,y-by;index=0
        if dx in (0,27) or dy in (0,5):index=119 if hurt or (s['health']<=30 and ticks&16) else 127
        elif 2<=dx<26 and 2<=dy<4:
            index=108
            if dx-2<width:index=127 if hurt else (119 if ticks&16 else 126) if s['health']<=30 else 126 if s['health']<=50 else 123
    if hurt and scene and (x<3 or x>=637 or y<35 or y>=445):index=119
    if not s['ready']:index=0
    return index


def world_label_window(x,y,mode):
    return mode==1 and any(left<=x<left+72 and top<=y<top+16
                          for left,top in [(32,116),(280,248),(504,376)])
