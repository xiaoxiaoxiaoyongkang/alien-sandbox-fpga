"""Deterministic, original RGB444 pixel art on the actual 640x480 raster.

The concept is a style reference. No part of its bitmap is used as game frames.
"""
import math
import random
from PIL import Image,ImageDraw

PALETTE=[
 0x001,0x012,0x112,0x113,0x123,0x124,0x224,0x234,0x235,0x245,0x335,0x346,0x446,0x447,0x557,0x668,
 0x224,0x335,0x346,0x447,0x558,0x669,0x77A,0x88B,0x99C,0xA9D,0xBBD,0xCBD,0xDDF,0xEEF,0xABC,0xDEF,
 0x112,0x334,0x556,0x778,0x99A,0xBBC,0xDDE,0xEFF,0x025,0x047,0x079,0x1AB,0x5DE,0x9FF,0xB63,0xFD8,
 0x214,0x325,0x436,0x658,0x86B,0xA8C,0xCBE,0xEDE,0x532,0x963,0xC84,0xFA4,0xFC7,0xFEA,0x135,0x268,
 0x212,0x323,0x435,0x546,0x657,0x768,0x879,0x98A,0xA9B,0xBAC,0xCBD,0xEDD,
 0x853,0xA64,0xB85,0xDA6,0xECB,0xFD8,0xFEA,0xFFD,
 0x013,0x025,0x046,0x068,0x09B,0x2BD,0x6DE,0xBFF,
 0x711,0xA22,0xC32,0xE43,0xF63,0xF94,0xFC5,0xFEA,
 0x123,0x146,0x269,0x39B,0x5CD,0x9EF,0xCFF,0xFFF,
 0x112,0x334,0x556,0x778,0x99A,0xBBC,0xDDE,0xEFF,0xF93,0xFC6,0xFE9,0xD43,0xA63,0x025,0x079,0x3CD,0x7EF,0x9AB,0xFD6,0xFFF]
BAYER=((0,8,2,10),(12,4,14,6),(3,11,1,9),(15,7,13,5))

def flat(im):return list(im.get_flattened_data() if hasattr(im,'get_flattened_data') else im.getdata())
def colors():return [tuple(((c>>s)&15)*17 for s in (8,4,0)) for c in PALETTE]
def rgb(im):
    result=Image.new('RGB',im.size);p=colors();result.putdata([p[v] for v in flat(im)]);return result

def background():
    im=Image.new('L',(640,480),2);d=ImageDraw.Draw(im);pal=colors()
    # Ordered quantization of a painted sky. Dither is baked only into the sky.
    sky_indices=list(range(16))+list(range(48,56));lookup={}
    for y in range(32,230):
        t=min(1,(y-32)/155)
        for x in range(640):
            nebula=math.exp(-((x-490)/165)**2-((y-102)/37)**2)
            noise=(BAYER[y&3][x&3]-7.5)*0.7
            target=(int(9+36*t+17*nebula+noise),int(10+16*t+3*nebula+noise),int(32+35*t+22*nebula+noise))
            if target not in lookup:lookup[target]=min(sky_indices,key=lambda n:sum((pal[n][k]-target[k])**2 for k in range(3)))
            im.putpixel((x,y),lookup[target])
    rng=random.Random(5202300)
    for _ in range(150):
        x,y=rng.randrange(4,636),rng.randrange(35,153)
        d.point((x,y),fill=rng.choice([14,21,24,30]));
        if rng.randrange(12)==0:d.line((x-1,y,x+1,y),fill=22);d.line((x,y-1,x,y+1),fill=22)
    # The ringed planet is hand drawn in native pixels, with a stepped glow.
    d.ellipse((482,42,535,91),fill=50);d.ellipse((488,46,532,87),fill=51)
    d.ellipse((492,50,528,85),fill=18);d.ellipse((493,50,524,78),fill=20)
    d.arc((494,51,528,86),70,240,fill=24,width=1)
    d.line((475,85,547,54),fill=53,width=3);d.line((476,85,547,54),fill=26,width=1)
    d.line((481,86,548,57),fill=50,width=1)
    layers=[
      ([(0,153),(34,137),(65,145),(104,101),(143,135),(182,117),(220,142),(264,98),(300,130),(338,108),(384,145),(425,100),(463,134),(504,115),(543,139),(590,94),(640,131)],20,26),
      ([(0,175),(42,151),(81,174),(125,129),(166,166),(203,151),(251,180),(300,137),(346,173),(392,147),(442,183),(486,143),(531,173),(581,141),(640,168)],19,23),
      ([(0,199),(41,177),(95,197),(139,171),(178,205),(226,181),(269,211),(316,176),(369,204),(416,182),(469,212),(514,181),(569,199),(609,177),(640,196)],16,19)]
    for li,(peaks,fill,edge) in enumerate(layers):
        d.polygon(peaks+[(640,240),(0,240)],fill=fill)
        for i in range(1,len(peaks)-1):
            x,y=peaks[i]
            if y<peaks[i-1][1] and y<peaks[i+1][1]:
                nx,ny=peaks[i+1];d.polygon([(x,y),(nx,ny),(x+10,y+23),(x+3,y+9)],fill=min(fill+2,25))
        d.line(peaks,fill=edge,width=1)
    for y in range(98,225):
        for x in range(640):
            value=im.getpixel((x,y))
            if 17<=value<=24 and ((x//2)*37+(y//2)*19)%71==0:im.putpixel((x,y),value-1)
    # Deep cave walls: broad dark facets instead of unrelated bright noise.
    d.rectangle((0,228,639,447),fill=2)
    for x,y,w,h in [(2,209,62,110),(95,205,79,148),(204,211,66,106),(295,212,68,152),(393,207,55,93),(469,205,78,161),(578,211,65,139),(51,319,50,114),(174,339,65,101),(344,328,63,117),(536,354,63,89)]:
        d.polygon([(x,y),(x+w,y+9),(x+w-12,y+h),(x+15,y+h-18),(x+5,y+32)],fill=4)
        d.polygon([(x+3,y+6),(x+w-9,y+14),(x+w-18,y+39),(x+17,y+31)],fill=6)
        d.line((x+w-13,y+42,x+w-24,y+h-8),fill=3,width=2)
        d.polygon([(x+11,y+50),(x+26,y+66),(x+15,y+90)],fill=1)
    for x,y in [(148,272),(307,186),(404,331),(578,351),(101,418)]:
        d.polygon([(x-5,y+10),(x-4,y-4),(x,y-12),(x+5,y+6),(x+11,y-3),(x+9,y+12)],fill=40)
        d.line((x,y-10,x+2,y+6),fill=41)
    # Base: bevels, segmented glazing, airlock and solar cells.
    d.polygon([(23,73),(30,65),(118,65),(130,74),(130,111),(23,111)],fill=32)
    d.polygon([(26,73),(32,67),(116,67),(126,75),(126,108),(26,108)],fill=37)
    d.rectangle((30,74,120,103),fill=35);d.rectangle((29,102,126,106),fill=59)
    d.line((30,68,116,68),fill=39);d.line((27,75,27,101),fill=38)
    d.rectangle((36,77,79,97),fill=32);d.rectangle((39,79,76,94),fill=42)
    d.polygon([(40,80),(75,80),(75,84),(52,86),(40,92)],fill=43)
    d.rectangle((46,86,52,94),fill=41);d.rectangle((65,83,70,94),fill=41)
    d.rectangle((94,73,118,108),fill=33);d.rectangle((98,77,114,106),fill=32)
    d.rectangle((109,85,112,90),fill=44)
    for x in range(96,118,6):d.line((x,107,x+3,104),fill=60,width=2)
    d.line((45,64,49,43),fill=35,width=2);d.polygon([(43,43),(87,43),(81,61),(38,61)],fill=32)
    d.polygon([(45,45),(84,45),(79,58),(41,58)],fill=19)
    for x in range(47,83,7):d.line((x,45,x-4,58),fill=26)
    d.line((43,51,82,51),fill=25);d.line((29,65,29,40),fill=35,width=2)
    d.rectangle((26,36,32,41),fill=59);d.point((29,36),fill=61)
    # Warm service lights and broken pipe.
    for x,y in [(188,244),(350,278),(451,351)]:
        d.ellipse((x-7,y-3,x+19,y+13),fill=48);d.rectangle((x,y,x+12,y+3),fill=33)
        d.line((x+2,y+4,x+10,y+4),fill=61)
    d.line([(235,370),(280,370),(280,382),(309,382),(314,392)],fill=56,width=5)
    d.line([(235,368),(282,368),(282,380),(309,380)],fill=58,width=1)
    for x,top,bottom in [(196,120,248),(260,224,340),(476,342,424)]:
        d.line((x,top,x,bottom),fill=35);d.line((x+10,top,x+10,bottom),fill=35)
        for y in range(top,bottom,8):d.line((x,y,x+10,y),fill=37)
        d.line((x+1,top,x+1,bottom),fill=33)
    # Rescue shuttle and low, baked engine glow.
    d.ellipse((497,419,580,438),fill=56);d.ellipse((503,423,565,434),fill=58)
    d.polygon([(496,430),(511,410),(533,406),(562,406),(572,393),(586,393),(581,414),(609,420),(605,430)],fill=32)
    d.polygon([(501,427),(514,412),(535,408),(564,409),(574,395),(582,395),(577,416),(606,421),(602,427)],fill=37)
    d.polygon([(516,412),(534,410),(530,420),(507,420)],fill=40)
    d.line((518,413,532,412),fill=44);d.rectangle((548,414,559,425),fill=34)
    d.line((546,424,568,424),fill=59,width=2);d.line((504,426,517,426),fill=59,width=3)
    d.line((618,431,618,395),fill=35);d.rectangle((615,391,621,396),fill=59);d.point((618,391),fill=61)
    d.rectangle((0,0,639,31),fill=0);d.rectangle((0,448,639,479),fill=0)
    return im

def actor(frame):
    im=Image.new('L',(32,40),0);d=ImageDraw.Draw(im)
    # Body x=4..19,y=4..31 matches the unchanged 16x28 screen collision box.
    d.polygon([(6,4),(18,4),(22,8),(22,14),(18,17),(6,16),(3,12),(3,8)],fill=108)
    d.polygon([(7,5),(17,5),(20,8),(20,13),(17,15),(6,14),(5,10)],fill=114)
    d.line((8,5,16,5),fill=127);d.line((5,8,5,11),fill=113)
    d.rectangle((12,8,20,12),fill=120);d.rectangle((13,8,19,11),fill=117)
    if frame!=1:d.line((14,8,19,8),fill=118)
    d.rectangle((2,15,7,25),fill=108);d.rectangle((3,16,6,23),fill=111)
    d.line((3,17,3,20),fill=124);d.rectangle((7,16,18,25),fill=108)
    d.rectangle((8,16,17,23),fill=113);d.line((9,16,16,16),fill=115)
    d.rectangle((10,19,14,21),fill=110);d.point((12,19),fill=123)
    if frame in (2,3,4,5):
        left=(4,6,8,6)[frame-2];right=(15,13,11,13)[frame-2]
    elif frame==6:left,right=7,14
    elif frame==7:left,right=4,16
    else:left,right=6,14
    d.line((10,24,left+1,29),fill=112,width=3);d.line((15,24,right+1,29),fill=113,width=3)
    d.rectangle((left,29,left+4,31),fill=108);d.line((left,29,left+3,29),fill=111)
    d.rectangle((right,29,right+4,31),fill=108);d.line((right,29,right+3,29),fill=111)
    if frame==6:d.line((7,18,4,20),fill=114,width=3)
    if frame==7:d.line((17,18,23,13),fill=114,width=3)
    else:d.line((16,19,23,19+((frame-2)%4 if frame in (2,3,4,5) else 1)),fill=114,width=3)
    ty=17 if frame==8 else 19 if frame==9 else 18
    d.rectangle((23,ty,30,ty+3),fill=108);d.rectangle((24,ty,29,ty+1),fill=111)
    d.rectangle((26,ty-2,29,ty-1),fill=116);d.point((30,ty+1),fill=118)
    return im

def icon(kind,size=24):
    im=Image.new('L',(size,size),0);d=ImageDraw.Draw(im)
    if size==16:
        if kind==0:d.rounded_rectangle((4,3,11,14),radius=1,fill=123);d.rectangle((6,0,9,3),fill=124);d.line((5,5,10,5),fill=127)
        elif kind==1:d.polygon([(8,0),(2,9),(7,9),(5,15),(13,6),(8,6)],fill=126)
        elif kind==2:d.polygon([(7,1),(13,6),(10,14),(3,13),(1,6)],fill=103);d.line((7,2,4,7),fill=106);d.line((8,3,11,6),fill=107)
        else:d.rectangle((3,4,12,14),fill=119);d.rectangle((5,1,10,4),fill=116);d.line((5,5,5,11),fill=117)
    elif kind==0:d.line((5,21,15,5),fill=111,width=3);d.line((8,4,21,10),fill=126,width=4);d.line((9,3,19,7),fill=127)
    elif kind==1:
        d.polygon([(2,20),(11,5),(21,20)],fill=79);d.line((9,12,12,7),fill=82);d.line((14,14,18,19),fill=77)
    elif kind==2:
        d.polygon([(11,1),(5,10),(4,17),(8,21),(16,21),(21,16),(18,10)],fill=88);d.line((9,8,6,15),fill=91,width=2)
    elif kind==3:
        d.line((9,23,13,10),fill=56,width=3);d.polygon([(11,16),(6,9),(12,0),(18,8),(16,15)],fill=96);d.polygon([(11,13),(10,8),(13,4),(15,9)],fill=99)
    elif kind==4:d.polygon([(2,18),(4,8),(14,4),(21,13),(18,21)],fill=69);d.line((5,8,13,5),fill=74,width=2);d.line((5,11,5,16),fill=71)
    else:
        d.polygon([(12,1),(4,12),(3,18),(7,22),(17,22),(22,17),(20,11)],fill=92)
        d.line((10,6,7,15),fill=95,width=2);d.line((7,18,16,18),fill=94,width=2)
    return im

def terrain():
    words=[]
    for frame in range(4):
        for mask in range(16):
            for y in range(4):
                for x in range(4):
                    delta=0
                    if not mask&1 and y==0:delta=3
                    elif not mask&1 and y==1:delta=1
                    elif not mask&4 and y==3:delta=-3
                    elif not mask&8 and x==0:delta=1
                    elif not mask&2 and x==3:delta=-1
                    rock=8+delta
                    sand=7 if not mask&1 and y==0 else 1 if not mask&4 and y==3 else 3+((x*3+y*5)%3)
                    water=7 if not mask&1 and y==0 else 5 if ((x+frame*2+y)&7)==0 else 2 if y>=2 else 3
                    lava=7 if not mask&1 and y==0 else 6 if ((x+frame+y*3)&7)==0 else 2+((x*3+y+frame)&3)
                    ore=3+((x+y*2)&3)
                    words.append(rock|(sand<<4)|(water<<8)|(lava<<12)|(ore<<16))
    return words

def masonry():
    result=[]
    for y in range(64):
        for x in range(64):
            course=y//16;bx=(x+[0,11,5,17][course])%32;by=y%16
            v=5+((x//32+course)&1)
            if bx==0 or by==0:v=1
            elif by==1:v=9
            elif bx==1:v=7
            elif by==15 or bx==31:v=3
            elif bx==30 or by==14:v=4
            elif (bx*13+by*19+course*17)%79==0:v=max(2,v-2)
            elif (bx+course*3)%29==0 and 6<=by<=9:v=2
            result.append(v)
    return result

def crystal():
    im=Image.new('L',(32,32),1);d=ImageDraw.Draw(im)
    d.polygon([(14,1),(25,10),(27,23),(18,31),(5,24),(2,11)],fill=3)
    d.polygon([(14,2),(17,13),(7,23),(3,11)],fill=5)
    d.polygon([(14,2),(24,10),(17,13)],fill=7)
    d.polygon([(17,13),(26,22),(19,29),(13,24)],fill=4)
    d.line([(14,3),(17,13),(7,23)],fill=6);d.line((4,12,8,8),fill=7)
    return flat(im)

def material_macro():
    result=[]
    for frame in range(4):
        sand=Image.new('L',(32,32),3);ds=ImageDraw.Draw(sand)
        rng=random.Random(501)
        for i in range(110):
            x,y=rng.randrange(32),rng.randrange(32);ds.point((x,y),fill=rng.choice([2,3,4,5]))
        water=Image.new('L',(32,32),2);dw=ImageDraw.Draw(water)
        dw.rectangle((0,18,31,31),fill=1)
        for x,y,length in [(2,5,9),(18,13,11),(7,24,8)]:
            for k in range(length):dw.point(((x+k+frame*2)%32,y),fill=5 if k<length-2 else 4)
            dw.point(((x+frame*2+1)%32,y-1),fill=3)
        dw.point(((25+frame)%32,29),fill=6)
        lava=Image.new('L',(32,32),3);dl=ImageDraw.Draw(lava)
        for x,y in [(1,3),(18,7),(9,20),(25,26)]:
            xx=(x+frame)%32;dl.rectangle((xx,y,min(31,xx+5),y+2),fill=1)
        for x,y in [(9,4),(26,13),(3,27),(17,25),(4,14)]:
            xx=(x+frame*2)%32;dl.line((xx,y,min(31,xx+3),y),fill=6);dl.point((xx,y+1),fill=4)
        a,b,c=flat(sand),flat(water),flat(lava)
        result.extend(a[i]|(b[i]<<4)|(c[i]<<8) for i in range(1024))
    return result

def compile_native(world,font):
    bg=background();actors=[actor(i) for i in range(10)]
    objects=[v for im in actors for v in flat(im)]+[v for i in range(6) for v in flat(icon(i))]+[v for i in range(4) for v in flat(icon(i,16))]
    glyphs=[]
    for ch in range(128):
        rows=font.get(chr(ch),[0]*7)+[0]
        glyphs.extend(row|((rows[i-1] if i else 0)<<8) for i,row in enumerate(rows))
    light=[]
    for y in range(64):
        for x in range(64):light.append(max(0,min(15,round((1-math.hypot(x,y)/55)*12))))
    sheet=Image.new('L',(320,40),0)
    for i,im in enumerate(actors):sheet.paste(im,(32*i,0))
    return {'background':flat(bg)[32*640:448*640],'objects':objects,'font':glyphs,
            'terrain':terrain(),'macro':material_macro(),'masonry':masonry(),'crystal':crystal(),'light':light,
            'background_png':rgb(bg),'actors_png':rgb(sheet),'palette':PALETTE}
