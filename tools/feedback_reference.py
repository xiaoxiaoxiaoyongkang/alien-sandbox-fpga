"""Independent pixel contract for the procedural gameplay feedback."""
def feedback_rgb(x,y,s):
    if s['mode']!=1 or not 32<=y<448:return None
    px,py,face,aim,t=s['px'],s['py'],s['facing'],s['aim'],s['ticks'];bits=s.get('run_stats',0)
    color=None;ax=px*2+8;ay=py*2+44
    if aim==0:col=(px+(8 if face else -6))//2;row=(py+(6 if s['tool'] else 0))//2
    else:col=(px+4)//2-1;row=(py+14)//2 if aim==2 else py//2-4
    left,top=col*4,row*4+32
    if left<=x<left+12 and top<=y<top+16 and (x in (left,left+11) or y in (top,top+15)):color=0x9cd
    fx=(bits>>116)&7;hc=(bits>>119)&255;hr=(bits>>127)&127;hx=hc*4+2;hy=hr*4+34
    if fx and bits&(1<<134):
        if (bits>>146)&7==0 and ((((bits>>144)&3)==0 and ay-1<=y<=ay+1 and min(ax,hx)<=x<=max(ax,hx)) or
             (((bits>>144)&3)!=0 and ax-1<=x<=ax+1 and min(ay,hy)<=y<=max(ay,hy))):color=0xfe9
        if fx==3 and x//4==hc and (y-32)//4==hr:color=0xfff
        spread=4-fx
        for i in range(6):
            dx=hx+(i%3-1)*(spread+2);dy=hy-(i//3+1)*spread+spread*spread//2
            if x==dx and dy<=y<=dy+1:color=0x9ef if i&1 else 0xfd8
    left,top=(468,188) if bits&(1<<72) else (260,292)
    if left<=x<left+48 and top<=y<top+4 and (x+y)%9==0:color=0xfd8
    if bits&(1<<135) and t&8 and ax-1<=x<=ax+1 and (ay-34<=y<=ay-28 or y==ay-24):color=0xfd8
    if s['fuel']==4 and t&8 and ax+(-12 if face else 6)<=x<ax+(-8 if face else 10) and ay-5<=y<ay+1:color=0xfe9
    if bits&(1<<53) and 314<=x<326 and 214<=y<226 and (x in (314,325) or y in (214,225)):color=0x7fa if t&8 else 0x275
    if ((bits>>4)&15)>=8 and 548<=x<560 and 402<=y<414 and (x in (548,559) or y in (402,413)):color=0x7fa if t&8 else 0xfff
    if bits&(1<<64) and y==32+((bits>>136)&127)*4 and t&8 and x%16<8:color=0xf63
    if (bits&(1<<64) and t&8) or (s['oxygen']<=20 and t%16<3):
        if x<3 or x>=637 or y<35 or y>=445:color=0xf33
    if not bits&(1<<72) and 436<=x<=448 and 220<=y<312 and (x in (436,448) or y%8==0):color=0x9ab
    return color

def scene_rgb(rgb,s):
    r,g,b=(rgb>>8)&15,(rgb>>4)&15,rgb&15;stats=s.get('run_stats',0)
    if stats&(1<<64) and s['ticks']&8:r=min(15,r+2);g//=2;b//=2
    return r*256+g*16+b
