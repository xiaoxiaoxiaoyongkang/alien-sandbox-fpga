"""Independent pixel mask specification for native crawler actors."""
def enemy_index(x,y,packed):
    result=None
    for a in [packed&0xffffffff,packed>>32]:
        if not a>>31:continue
        u=x-2*(a&511)+4;v=y-2*((a>>9)&255)-28
        if not(0<=u<24 and 0<=v<24):continue
        flash=(a>>22)&7
        if not (a>>30)&1:
            if 4<=u<20 and (u==v or u+v==23):result=126
            continue
        tone=None
        leg=(a>>20)&1
        if (v in (9+leg,17-leg) and (u<6 or u>=18)) or (v==13 and (u<5 or u>=19)):tone=119
        for x0,y0,x1,y1,color in [(4,5,20,21,108),(6,6,18,19,119 if v in (10,15) else 126),(9,7,15,18,95)]:
            if x0<=u<x1 and y0<=v<y1:tone=color
        face=(a>>19)&1
        if (16<=u<22 if face else 2<=u<8) and 9<=v<17:tone=119
        if u==(19 if face else 4) and v in (10,14):tone=127
        if v==2 and 6<=u<18:tone=123 if u<6+((a>>17)&3)*4 else 108
        if tone is not None:result=127 if flash&1 else tone
    return result
