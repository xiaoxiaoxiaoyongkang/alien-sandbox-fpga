"""Compile layered production art and the live world into FPGA ROMs."""
from pathlib import Path
import hashlib
import json
import random
import argparse
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets"
CONFIG=json.loads((ROOT/'project.json').read_text(encoding='utf-8'))
WORLD_H=CONFIG['world_height']
SCENE_TOP=CONFIG['scene_top']
SCENE_BOTTOM=SCENE_TOP+WORLD_H*2
def wy(y):return y if y<=160 else 160+(y-160)*5//6
def flat(image):
    getter=getattr(image,'get_flattened_data',None)
    return list(getter() if getter else image.getdata())
PALETTE = [
    0x000,0x112,0x113,0x214,0x325,0x224,0x447,0x669,
    0xA9C,0xBCD,0xEEF,0x9AB,0x556,0xFD6,0xF93,0xD43,
    0xA63,0xDB6,0xFE9,0x035,0x068,0x09A,0x4DE,0xA32,
    0xF63,0xFC5,0x001,0x112,0x446,0xCCE,0x7CA,0x275,
    0x778,0x224,0x335,0x547,0x225,0x336,0x647,0x97A,
    0x457,0x126,0x18B,0x7EF,0xFDC,0xD98,0xA76,0x653,
    0x522,0x822,0xB43,0xE75,0xEC8,0x877,0x4A9,0x3CE,
    0xA8B,0xCBE,0xBBD,0x566,0x243,0x182,0x39B,0xFFF,
]
PALETTE += [
    0x112,0x223,0x335,0x447,0x558,0x769,0xA9C,0xCDF,
    0x853,0xA64,0xC85,0xDB6,0xECA,0xFD8,0xFEA,0xFFD,
    0x013,0x024,0x035,0x046,0x068,0x09A,0x3CD,0x9EF,
    0x711,0xA22,0xC32,0xE43,0xF63,0xF94,0xFC5,0xFEA,
    0x035,0x057,0x079,0x19B,0x3CD,0x6DE,0x9EF,0xDFF,
]+[
    0x212,0x323,0x435,0x657,0x878,0xAA9,0xCCB,0xFEC,
    0x013,0x124,0x235,0x346,0x568,0x78A,0xACE,0xCEF,
    0x425,0x647,0x87A,0xB9C,0x69A,0x9CD,0xACE,0xFFF,
]
FONT = {
    "A":[14,17,17,31,17,17,17],"B":[30,17,17,30,17,17,30],
    "C":[15,16,16,16,16,16,15],"D":[30,17,17,17,17,17,30],
    "E":[31,16,16,30,16,16,31],"F":[31,16,16,30,16,16,16],
    "G":[15,16,16,23,17,17,15],"H":[17,17,17,31,17,17,17],
    "I":[14,4,4,4,4,4,14],"J":[7,2,2,2,18,18,12],
    "K":[17,18,20,24,20,18,17],"L":[16,16,16,16,16,16,31],
    "M":[17,27,21,21,17,17,17],"N":[17,25,21,19,17,17,17],
    "O":[14,17,17,17,17,17,14],"P":[30,17,17,30,16,16,16],
    "Q":[14,17,17,17,21,18,13],"R":[30,17,17,30,20,18,17],
    "S":[15,16,16,14,1,1,30],"T":[31,4,4,4,4,4,4],
    "U":[17,17,17,17,17,17,14],"V":[17,17,17,17,17,10,4],
    "W":[17,17,17,21,21,21,10],"X":[17,17,10,4,10,17,17],
    "Y":[17,17,10,4,4,4,4],"Z":[31,1,2,4,8,16,31],
    "0":[14,17,19,21,25,17,14],"1":[4,12,4,4,4,4,14],
    "2":[14,17,1,2,4,8,31],"3":[30,1,1,14,1,1,30],
    "4":[2,6,10,18,31,2,2],"5":[31,16,16,30,1,1,30],
    "6":[14,16,16,30,17,17,14],"7":[31,1,2,4,8,8,8],
    "8":[14,17,17,14,17,17,14],"9":[14,17,17,15,1,1,14],
    "/":[1,2,2,4,8,8,16],"%": [17,2,4,4,4,8,17],
    "-": [0,0,0,31,0,0,0],":":[0,4,4,0,4,4,0],
    ".":[0,0,0,0,0,12,12],"+": [0,4,4,31,4,4,0],
    "<":[1,2,4,8,4,2,1],">": [16,8,4,2,4,8,16],
}

def save_hex(name, data, width=2):
    (OUT/name).write_text("".join(f"{int(x):0{width}x}\n" for x in data),encoding="ascii")

def save_banks(prefix,data,width):
    size=CONFIG['memory_bank_words']
    assert size==4096, 'RTL native bank geometry must match'
    for start in range(0,len(data),size):save_hex(f'{prefix}_{start//size:02}.hex',data[start:start+size],width)

def help_panel(refresh=False):
    """A single 32768-bit Chinese instruction tile, displayed at 2x size."""
    image=Image.new('1',(256,128),0);draw=ImageDraw.Draw(image);draw.fontmode='1'
    font_path=Path('C:/Windows/Fonts/msyh.ttc')
    if ((OUT/'help_cn.png').exists() and not refresh) or not font_path.exists():
        # Rebuilds on non-Windows keep the supplied, hash-bound bitmap.
        image=Image.open(OUT/'help_cn.png').convert('1')
    else:
        lines=[(0,'异星沙盒：三次下潜',17),(25,'左上基地补给 中部营地 右下飞船撤离',12),
          (42,'4蓝矿=1C；C随身 BANK已存；E补满',13),
          (59,'先存4再凑8；警报后90秒到飞船E',14),
          (76,'A/D走 W跳 J单次 1-6工具 I/K/F瞄准',13),
          (93,'E交互 P暂停 M静音 R重试/双击重开',12),
          (111,'L换地图；J需点按；满4C先回左上',12)]
        for y,text,size in lines:
            while True:
                font=ImageFont.truetype(str(font_path),size)
                if draw.textlength(text,font=font)<=252 or size<=9:break
                size-=1
            assert draw.textlength(text,font=font)<=252,'Chinese help line exceeds tile'
            left=int((256-draw.textlength(text,font=font))/2)
            draw.text((left,y-3),text,font=font,fill=1)
    image.save(OUT/'help_cn.png');save_hex('help_cn.hex',[int(bool(v)) for v in flat(image)],1)

def world(include_sand=True):
    im=Image.new("L",(160,WORLD_H),0)
    d=ImageDraw.Draw(im)
    def poly(points,mat=1): d.polygon([(x//2,wy(y)//2) for x,y in points],fill=mat)
    poly([(0,40),(68,40),(94,58),(116,62),(120,74),(104,80),(70,64),(0,64)])
    poly([(104,106),(174,106),(184,96),(198,96),(201,120),(174,124),(150,118),(116,122),(104,122)])
    poly([(198,38),(210,40),(220,92),(230,104),(230,144),(210,142),(200,120)])
    poly([(224,96),(308,96),(318,72),(320,110),(238,116)])
    poly([(42,150),(86,150),(106,140),(126,146),(130,160),(98,174),(50,166)])
    poly([(110,152),(178,148),(196,142),(222,144),(238,158),(260,164),(264,176),(228,172),(200,158),(166,162),(144,174),(126,170)])
    poly([(0,174),(20,174),(28,184),(82,184),(92,174),(112,172),(128,184),(136,208),(0,224)])
    poly([(0,208),(320,208),(320,224),(0,224)])
    # Chambers and floor beds are collision data, not painted scenery.
    poly([(28,180),(78,180),(84,194),(78,204),(34,204),(26,196)],0)
    poly([(30,186),(80,186),(82,196),(76,202),(34,202),(28,196)],4)
    # A real irregular rock bowl, not a floating rectangular liquid stamp.
    d.polygon([(68,96),(71,92),(91,92),(98,97),(99,102),(67,102)],fill=1)
    basin=[(71,94),(89,94),(96,98),(95,101),(91,102),(74,102),(69,100)]
    d.polygon(basin,fill=0)
    # Fill the lowest available basin cells first, preserving all 160 lava units.
    mask=Image.new('L',(160,WORLD_H),0);ImageDraw.Draw(mask).polygon(basin,fill=1)
    slots=[(r,c) for r in range(WORLD_H-2,-1,-1) for c in range(160) if mask.getpixel((c,r))]
    assert len(slots)>=160
    for r,c in slots[:160]:im.putpixel((c,r),5)
    # Four reachable fuel-mineral seams. 4 blue cells produce one fuel unit.
    for x,y in [(184,100),(116,114),(112,148),(210,150),(90,58)]:
        poly([(x-4,y-4),(x+4,y-6),(x+6,y+2),(x+2,y+8),(x-4,y+4)],2)
    # Small flammable reservoir near the hot chamber.
    poly([(132,182),(138,182),(138,192),(132,192)],8)
    for x,top,bottom in [(98,44,108),(130,96,154),(238,150,204)]:
        d.rectangle(((x-2)//2,wy(top)//2,(x+8)//2,wy(bottom)//2),fill=0)
    d.rectangle((8,20,32,20),fill=6)
    d.rectangle((74,53,85,53),fill=6)  # Relay camp support, away from sand/lava basins.
    d.rectangle((0,0,0,WORLD_H-1),fill=6);d.rectangle((159,0,159,WORLD_H-1),fill=6)
    d.rectangle((0,WORLD_H-1,159,WORLD_H-1),fill=6)
    if include_sand:
        layout=json.loads((OUT/'sand_layout.json').read_text(encoding='utf-8'))
        assert layout['model_sha256']==hashlib.sha256((ROOT/'rtl/as_material.v').read_bytes()).hexdigest(), 'Regenerate sand layout: python tools/settle_seed.py'
        assert len(layout['cells'])==412 and len({tuple(p) for p in layout['cells']})==412
        for row,col in layout['cells']:
            assert im.getpixel((col,row))==0, 'Sand layout overlaps solid/material'
            im.putpixel((col,row),3)
    return im

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--refresh-help',action='store_true');args=parser.parse_args()
    from art_painted import compile_native
    OUT.mkdir(exist_ok=True)
    legacy=world()
    from mission_layouts import make_layout,contract,LEVELS
    w=make_layout(legacy,0);w2=make_layout(legacy,1)
    from rock_support import structuralize
    legacy,legacy_support=structuralize(legacy)
    w,support_a=structuralize(w);w2,support_b=structuralize(w2)
    (OUT/'rock_support.json').write_text(json.dumps({'legacy':legacy_support,'A':support_a,'B':support_b},indent=2))
    # Historical physics fixture is retained, never instantiated as a level ROM.
    save_hex('physics_seed.hex',flat(legacy));save_banks('physics',flat(legacy),2)
    save_hex('level2.hex',flat(w2));save_banks('level2',flat(w2),2)
    (OUT/'mission_layouts.json').write_text(json.dumps([contract(0),contract(1)],indent=2))
    level_header='`ifndef AS_LEVEL_LAYOUT_VH\n`define AS_LEVEL_LAYOUT_VH\n'
    for label,level in zip(['A','B'],LEVELS):
        for prefix,key in [('BEAM','sand_beam'),('FUEL','fuel_gate'),('TRENCH','water_trench')]:
            c0,r0,c1,r1=level[key]
            for field,value in [('LEFT',c0),('TOP',r0),('RIGHT',c1),('BOTTOM',r1)]:
                level_header+=f'`define AS_{label}_{prefix}_{field} {value}\n'
        for i in range(5):
            x,top,bottom=(level['ladders'][i] if i<len(level['ladders']) else [0,0,0])
            for field,value in [('X',x),('TOP',top),('BOTTOM',bottom),('EN',int(i<len(level['ladders'])))]:
                level_header+=f'`define AS_{label}_L{i}_{field} {value}\n'
        for name,key in [('START','starter'),('SAND','sand_ore'),('WATER','water_ore')]:
            c0,r0,c1,r1=level[key]
            for field,value in [('LEFT',c0*4),('RIGHT',(c1+1)*4),('TOP',r0*4+32),('BOTTOM',(r1+1)*4+32),
                                ('GEM_X',(c0+c1+1)*2-16),('GEM_Y',(r0+r1+1)*2+16)]:
                level_header+=f'`define AS_{label}_{name}_{field} {value}\n'
    (ROOT/'rtl/as_level_layout.vh').write_text(level_header+'`endif\n',encoding='ascii')
    art=compile_native(w.point(lambda v:v&15),FONT)
    save_hex('world.hex',flat(w));save_banks('world',flat(w),2)
    save_hex('background_native.hex',art['background'],2)
    save_hex('rock_tones.hex',art['rock_tones'],1)
    save_hex('scene_native.hex',art['scene'],3);save_banks('scene',art['scene'],3)
    save_hex('object_atlas.hex',art['objects'],2);save_banks('actor',art['objects'],2)
    save_hex('palette.hex',art['palette'],3);save_hex('font.hex',art['font'],4)
    help_panel(args.refresh_help)
    save_hex('terrain_atlas.hex',art['terrain'],5);save_hex('material_macro.hex',art['macro'],3);save_hex('masonry.hex',art['masonry'],1)
    save_hex('crystal.hex',art['crystal'],1);save_hex('light.hex',art['light'],1)
    # Remove only the obsolete generated HEX files, never user assets.
    for name in ['scene_packed.hex','material_tiles.hex']:(OUT/name).unlink(missing_ok=True)
    for path in OUT.glob('background_[0-9][0-9].hex'):path.unlink()
    art['background_png'].save(OUT/'background.png');art['actors_png'].save(OUT/'actor_sheet.png')
    art['actors_png'].crop((0,0,32,40)).save(OUT/'astronaut.png')
    art['stone_png'].save(OUT/'rock_tones.png');art['crystal_png'].save(OUT/'crystal.png')
    kinds=[v&15 for v in flat(w)];counts={str(i):kinds.count(i) for i in range(10)}
    meta={'version':CONFIG['version'],'render_size':[640,480],'world_grid':[160,WORLD_H],
          'world_cell_bits':8,'palette_bits':12,'palette_entries':128,'materials':counts,
          'background_words':len(art['background']),'background_bits':6,'scene_word_bits':9,'rock_tone_bits':3,'actor_words':len(art['objects']),
          'actor_frames':10,'actor_frame_size':[32,40],'memory_bank_words':4096,
          'source':'Generated production bitmap layers, quantized to RGB444; live collision and material simulation select each pixel, not a prerecorded game frame',
          'art_source_sha256':art['source_hashes'],
          'files':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(OUT.glob('*.hex'))}}
    (OUT/'manifest.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    defs={'WORLD_W':160,'WORLD_H':WORLD_H,'WORLD_N':160*WORLD_H,'SCENE_TOP':16,'SCENE_BOTTOM':224,
          'SCENE_PIXELS':640*WORLD_H*4,'ACTOR_WORDS':len(art['objects']),
          'MATERIAL_READS':14,'MATERIAL_CYCLES':33,'MATERIAL_MAX_CYCLES':141670}
    header='`ifndef AS_CONFIG_VH\n`define AS_CONFIG_VH\n'+''.join(f'`define AS_{k} {v}\n' for k,v in defs.items())+'`endif\n'
    (ROOT/'rtl/as_config.vh').write_text(header,encoding='ascii')
    layout=json.loads((OUT/'ui_layout.json').read_text())
    header='`ifndef AS_UI_LAYOUT_VH\n`define AS_UI_LAYOUT_VH\n'+''.join(f'`define AS_UI_{k.upper()} {v}\n' for k,v in layout.items() if isinstance(v,int))
    for name in ['panel','notice']:
        for k,v in zip(['LEFT','TOP','RIGHT','BOTTOM'],layout[name]):header+=f'`define AS_UI_{name.upper()}_{k} {v}\n'
    (ROOT/'rtl/as_ui_layout.vh').write_text(header+'`endif\n',encoding='ascii')
    print('ASSETS_PASS native640 / live-autotile / ten actor poses / RGB444')

if __name__=='__main__':main()
