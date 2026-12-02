"""Compile authored bitmap layers to a nine-bit, resource-bounded scene ROM.

The RGB source art is made with image_gen. This module only resamples,
quantizes and packs it for the FPGA. Game frames are never supplied by a PC.
Bits 5:0 are backdrop indices; bits 8:6 are rock tones. The live world chooses
whether a backdrop pixel or a rock pixel is visible, including after mining.
"""
from pathlib import Path
import hashlib
from PIL import Image
from art_native import compile_native as compile_original, flat, PALETTE

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT/'art/source'

def rgb444(c):
    r,g,b = (max(0,min(15,(int(v)+8)//17)) for v in c[:3])
    return (r<<8)|(g<<4)|b

def expand(c):return tuple(((c>>s)&15)*17 for s in (8,4,0))

def nearest(p,colors):
    return min(range(len(colors)),key=lambda i:sum((p[k]-colors[i][k])**2 for k in range(3)))

def compile_native(world,font):
    art=compile_original(world,font)
    # Match the actual VGA raster. The source is not an alternate game map.
    backdrop=Image.open(SOURCES/'background_painted_v06.png').convert('RGB').resize((640,480),Image.Resampling.LANCZOS)
    terrain=Image.open(SOURCES/'terrain_painted_v06.png').convert('RGB').resize((640,480),Image.Resampling.LANCZOS)
    visible_source=backdrop.crop((0,32,640,448))
    adaptive=visible_source.quantize(colors=48,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    table=adaptive.getpalette()
    # A naive whole-cave histogram erases the small orange/teal ship and base.
    # Reserve sixteen prop colors rather than allocating all slots to purple.
    accents=[0x223,0x556,0x99B,0xDDE,0x035,0x068,0x09A,0x2CD,
             0x7EF,0x853,0xA64,0xD83,0xF93,0xFD6,0xFEA,0xFFF]
    palette=[rgb444(table[i*3:i*3+3]) for i in range(48)]+accents+list(PALETTE[64:])
    # Palette entry zero remains a HUD/cursor-independent near-black. Remap
    # background indices instead of silently changing the sampled sky color.
    darkest=min(range(64),key=lambda i:sum(expand(palette[i])))
    palette[0],palette[darkest]=palette[darkest],palette[0]
    palette[0]=0x001
    palette_image=Image.new('P',(1,1));palette_image.putpalette([v for c in palette[:64] for v in expand(c)])
    quant=visible_source.quantize(palette=palette_image,dither=Image.Dither.NONE)
    background=flat(quant)
    # Muted purple-grey stone, with reserved top tones for live bevel/light.
    palette[64:76]=[0x212,0x323,0x435,0x546,0x657,0x768,0x879,0xA9B,0xBAC,0xCBD,0xDDE,0xEEF]
    rock_colors=[expand(c) for c in palette[64:72]]
    pixels=flat(terrain);cells=flat(world);tones=[];lookup={}
    fallback=art['masonry']
    for y in range(32,448):
        for x in range(640):
            cell=cells[((y-32)//4)*160+x//4]&15
            if cell in (1,6):
                c=pixels[y*640+x]
                if c not in lookup:lookup[c]=nearest(c,rock_colors)
                tone=lookup[c]
            else:
                # Player-placed stone has a complete texture even in former air.
                tone=max(0,min(7,fallback[(y%64)*64+x%64]-2))
            tones.append(tone)
    # Preserve original texture boundaries: the imported image contributes
    # surface tones only. Any generated crystal/actor/background is discarded.
    art['background']=background;art['rock_tones']=tones
    art['scene']=[bg|(tone<<6) for bg,tone in zip(background,tones)]
    art['palette']=palette
    bg_png=Image.new('RGB',(640,480),expand(palette[0]))
    visible=Image.new('RGB',(640,416));visible.putdata([expand(palette[i]) for i in background]);bg_png.paste(visible,(0,32))
    art['background_png']=bg_png
    stone_png=Image.new('RGB',(640,416));stone_png.putdata([expand(palette[64+i]) for i in tones]);art['stone_png']=stone_png
    # Native alpha is preserved in the source. For hardware, precompose it
    # against the mineral's dark teal base and quantize to eight facet colors.
    gem=Image.open(SOURCES/'crystal_painted_v06.png').convert('RGBA').resize((32,32),Image.Resampling.LANCZOS)
    gem_colors=[expand(c) for c in palette[100:108]];gem_values=[]
    for r,g,b,a in flat(gem):
        # Alpha zero is a cutout, rendered as exposed rock by the live shader.
        c=tuple((v*a+base*(255-a)+127)//255 for v,base in zip((r,g,b),gem_colors[0]))
        gem_values.append(0 if a<48 else max(1,nearest(c,gem_colors)))
    art['crystal']=gem_values
    gem_png=Image.new('RGBA',(32,32));gem_png.putdata([(*gem_colors[v],255 if v else 0) for v in gem_values]);art['crystal_png']=gem_png
    art['source_hashes']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(SOURCES.glob('*.png'))}
    return art
