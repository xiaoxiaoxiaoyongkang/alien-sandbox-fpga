"""Independent integer specification for water/lava output palette indices."""
def liquid_index(material,mask,x,y,ticks,macro,background):
    lava=material==5
    fx=(x+((ticks>>(4 if lava else 3))&31))&255
    fy=(y-((ticks>>(6 if lava else 5))&15))&255
    h=(fx//16)^(((fy//16&3)<<2)|(fy//64))
    cx=4+2*(h&3);cy=5+2*((h>>2)&3)
    distance=abs((fx%16)-cx)+abs((fy%16)-cy)//2
    top,east,bottom,west=[not(mask&(1<<i)) for i in range(4)]
    u,v=x%4,y%4
    def noise(ix,iy):
        ix&=31;iy&=31
        z=(((iy&3)<<6)|(ix<<1))^(((ix&3)<<6)|(iy<<1)|1)
        z=(z^(z<<3))&255
        z=(z+((z&15)<<4)+(z>>4)+0x59)&255
        return (z>>4)^(z&15)
    def blend(a,b,q):return a*(4-q)+b*q
    ix,iy=fx>>3,fy>>3
    first=blend(noise(ix,iy),noise(ix+1,iy),(fx>>1)&3)
    second=blend(noise(ix,iy+1),noise(ix+1,iy+1),(fx>>1)&3)
    heat=blend(first,second,(fy>>1)&3)>>4
    if lava:
        index=92 if heat<4 else 93 if heat<6 else 98 if heat==6 else 95 if heat<10 else 96 if heat<13 else 97
        if (west and u==0) or (east and u==3):index=96
        if top and v<2:index=96 if v%2 else 98
    else:
        index=86
        if heat<5:index=85
        if heat>10 and y%4==1:index=89
        if (west and u==0) or (east and u==3):index=88
        if top and v<2:index=89 if v%2 else 91
    ripple=(x+((ticks>>2)&7))&7
    if ((top and west and u==0 and v==0) or
        (top and east and u==3 and v==0) or (top and bottom and west and u==0 and v==3) or
        (top and bottom and east and u==3 and v==3)):
        index=background
    return index

def write_cases(root):
    def words(name):return [int(v,16) for v in (root/'assets'/name).read_text().split()]
    macro=words('material_macro.hex');bg=words('background_native.hex');pal=words('palette.hex')
    cases=[]
    for mat in (4,5):
        for mask in range(16):
            for tick in (0,4,16,32,64,96,128,255):
                for pixel in range(16):
                    x=256+16*(mask%16)+pixel%4;y=256+16*(mask%8)+pixel//4
                    tex=macro[((tick>>2)&3)*1024+(y%32)*32+x%32]
                    expected=pal[liquid_index(mat,mask,x,y,tick,tex,bg[(y-32)*640+x])]
                    word=((((((mat<<4)|mask)<<10)|x)<<10)|y)
                    word=(word<<32)|tick;word=(word<<12)|expected
                    cases.append(f'{word:018x}\n')
    assert len(cases)==4096
    (root/'build/reports/liquid_cases.hex').write_text(''.join(cases))
