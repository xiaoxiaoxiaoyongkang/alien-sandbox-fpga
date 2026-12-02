"""Two collision layouts sharing one approved backdrop and material/actor atlas.
All gates are real cells. No frames or simulation decisions come from the PC.
"""
from PIL import Image,ImageDraw

LEVELS=[
 {'name':'Terraced Cavern','starter':[42,25,45,28],'sand_ore':[70,76,73,77],
  'water_ore':[149,64,152,65],'sand_beam':[63,65,78,65],
  'sand_patch':[65,63,76,64],'water_trench':[132,69,143,79],
  'water_room':[113,59,158,69],'fuel_gate':[119,72,122,72],
  'fuse':[119,73,119,76],
  'ladders':[[98,44,108],[130,96,154],[238,130,196],[218,94,140]]},
 {'name':'Sunken Rift','starter':[42,25,45,28],'sand_ore':[122,45,125,46],
  'water_ore':[14,64,17,65],'sand_beam':[115,39,130,39],
  'sand_patch':[117,37,128,38],'water_trench':[28,69,43,79],
  'water_room':[6,59,62,69],'fuel_gate':[96,77,99,77],
  'fuse':[96,78,96,81],
  'ladders':[[98,44,108],[118,94,186],[176,64,106],[194,96,186],[288,80,186]]},
]

def rift_layout(base):
    """A new silhouette and opposite mining loop; shared spawn/camp/ship only."""
    w=Image.new('L',(160,104),0);d=ImageDraw.Draw(w)
    # Retain the familiar tutorial ledge. Everything below/right is rebuilt.
    tutorial=make_layout(base,0)
    w.paste(tutorial.crop((0,0,61,44)),(0,0));d=ImageDraw.Draw(w)
    d.polygon([(47,53),(85,53),(88,56),(88,60),(48,60)],fill=1)
    d.polygon([(63,54),(88,54),(88,68),(107,74),(107,87),(84,91),(70,85),(63,85)],fill=1)
    # A broad, settled lower sand bed replaces A's upper-right heap.
    d.rectangle((5,79,54,95),fill=6);d.rectangle((6,81,53,94),fill=0)
    slots=[(c,r) for r in range(94,80,-1) for c in range(6,54)]
    for c,r in slots[:412]:w.putpixel((c,r),3)
    # The cold mine is now LEFT of the lava, approached from the right.
    d.rectangle((6,59,63,73),fill=0)
    d.rectangle((6,59,62,59),fill=6);d.rectangle((6,69,62,69),fill=6)
    d.rectangle((6,59,6,69),fill=6)
    d.rectangle((27,70,44,80),fill=6);d.rectangle((28,69,43,79),fill=5)
    d.rectangle((14,64,17,65),fill=2)
    d.rectangle((56,44,64,86),fill=0)
    # The second mine is on the high right-hand deck, above the camp.
    d.polygon([(90,50),(141,50),(141,56),(127,59),(107,58),(90,54)],fill=1)
    d.rectangle((86,30,89,60),fill=0)
    d.rectangle((110,34,139,49),fill=0)
    d.rectangle((114,34,132,34),fill=6)
    d.rectangle((117,37,128,38),fill=3);d.rectangle((115,39,130,39),fill=1)
    for c in [117,128]:d.rectangle((c,40,c,49),fill=1)
    d.rectangle((122,45,125,46),fill=2)
    # A tall rift and a fire-opened descent, instead of A's upward shortcut.
    d.rectangle((117,54,125,88),fill=1)
    d.rectangle((94,60,101,88),fill=6);d.rectangle((95,54,100,98),fill=0)
    d.rectangle((90,77,108,77),fill=6);d.rectangle((95,77,100,77),fill=0)
    d.rectangle((96,77,99,77),fill=9);d.rectangle((96,78,96,81),fill=9)
    # A visibly flooded right-hand descent is the alternative evacuation path.
    d.polygon([(151,28),(158,20),(158,95),(150,92)],fill=1)
    d.rectangle((142,42,149,98),fill=0)
    d.polygon([(129,71),(151,71),(156,76),(155,84),(127,84),(125,77)],fill=1)
    d.rectangle((130,70,153,82),fill=0)
    water_slots=[(c,r) for r in range(82,71,-1) for c in range(130,154)]
    for c,r in water_slots[:120]:w.putpixel((c,r),4)
    d.rectangle((0,100,159,102),fill=1)
    d.rectangle((8,12,32,19),fill=0);d.rectangle((8,20,32,20),fill=6)
    d.rectangle((74,45,85,52),fill=0);d.rectangle((74,53,85,53),fill=6)
    d.rectangle((0,0,0,103),fill=6);d.rectangle((159,0,159,103),fill=6)
    d.rectangle((0,103,159,103),fill=6)
    # Common buried geothermal/bedrock footer keeps the last ROM bank shared.
    # It is below the walking deck; every shared source byte is still checked.
    w.paste(base.crop((0,102,160,104)),(0,102))
    return w

def make_layout(base,variant=0):
    if variant:return rift_layout(base)
    w=base.copy();d=ImageDraw.Draw(w)
    # Exactly 16 starter cells and two deep eight-cell seams (32 -> BANK 8).
    for y in range(104):
        for x in range(160):
            if w.getpixel((x,y))==2:w.putpixel((x,y),1)
    starter=(42,25) if not variant else (45,28)
    d.rectangle((*starter,starter[0]+3,starter[1]+3),fill=2)
    # Supported sand arch: the drill can remove the beam; side entry or player
    # supports avoid standing below it. Initial solids hold the real particles.
    shift=-7 if variant else 0
    d.rectangle((60+shift,62,91+shift,80),fill=0)
    d.rectangle((60+shift,80,91+shift,80),fill=6)
    d.rectangle((64+shift,62,78+shift,62),fill=6)
    d.rectangle((65+shift,63,76+shift,64),fill=3)
    d.rectangle((63+shift,65,78+shift,65),fill=1)
    # Real supports touch the floor; the old two-cell air gap made the entire
    # arch hang only because v0.18 treated all authored rock as immobile.
    for col in [65+shift,76+shift]:d.rectangle((col,66,col,79),fill=1)
    d.rectangle((70+shift,76,73+shift,77),fill=2)
    # Low ceiling with four logical pixels of headroom and a 12-cell-wide, 11-cell-deep well.
    # Its 22 logical pixels exceed the 20-pixel jump; the bottom stays clear
    # of the original ship. Water quenches real lava into walkable stone.
    d.rectangle((107,59,157,73),fill=0)
    d.rectangle((113,59,158,59),fill=6)
    d.rectangle((113,69,158,69),fill=6)
    d.rectangle((157,59,158,69),fill=6)
    trench=135 if variant else 132
    d.rectangle((trench-1,70,trench+12,80),fill=6)
    d.rectangle((trench,69,trench+11,79),fill=5)
    d.rectangle((149,64,152,65),fill=2)
    # Four bonded fuel cells seal the upward shortcut. Drill and sand cannot
    # erase them. Ignition spreads through all four and an optional fuel trail.
    d.rectangle((110,72,137,72),fill=6)
    d.rectangle((118,69,123,71),fill=0)
    d.rectangle((118,72,123,72),fill=0)
    d.rectangle((119,72,122,72),fill=9)
    for y in range(73,77):w.putpixel((119,y),9)  # Bonded fuse: flames occupy the retreat shaft.
    # Open return route connects the existing ladder to the camp. A small
    # side foothold helps the player reach the ladder without blocking it.
    d.rectangle((86,45,110,52),fill=0)
    d.rectangle((86,53,106,53),fill=1)
    d.rectangle((107,49,112,86),fill=0)
    d.rectangle((107,45,110,48),fill=0)
    d.rectangle((107,78,108,78),fill=1)
    d.rectangle((110,71,110,71),fill=1)
    # Spawn/camp safety: reserved volume cannot be painted by tools.
    d.rectangle((8,12,32,19),fill=0);d.rectangle((8,20,32,20),fill=6)
    d.rectangle((74,45,85,52),fill=0);d.rectangle((74,53,85,53),fill=6)
    return w

def contract(variant=0):
    if variant:
        return {**LEVELS[1],'starter_cells':16,'deep_seams':[8,8],'bank_goal':8,
                'water_trench_columns':list(range(28,44)),'water_trench_rows':[69,79],
                'water_ceiling_row':59,'water_floor_row':69,'water_blue_cells':[14,64,17,65],
                'water_approach':'from_right','sand_beam_row':39,'sand_cells':24,
                'heap_region':[6,81,53,94],'bonded_fuel_gate_cells':4,'retreat_fuse_cells':4,
                'fuel_gate_cells':[[77,c] for c in range(96,100)],'layout':1,
                'water_trench_depth_logic_pixels':22,'relay_unlock':2,'second_dive_bank':4,
                'evacuation_seconds':90,'mining_yield_cells':4}
    return {**LEVELS[0],'starter_cells':16,'deep_seams':[8,8],'bank_goal':8,
            'water_trench_columns':list(range(135 if variant else 132,(135 if variant else 132)+12)),
            'water_ceiling_row':59,'water_floor_row':69,'water_blue_cells':[149,64,152,65],
            'return_corridor':[86,45,110,52],'return_ladder_shaft':[107,49,112,86],
            'ladder_entry_foothold':[110,71],'fire_opening_columns':[118,123],
            'water_trench_rows':[69,79],'water_trench_depth_logic_pixels':22,
            'sand_beam_row':65,'sand_cells':24,'bonded_fuel_gate_cells':4,'retreat_fuse_cells':4,
            'fuel_gate_cells':[[72,c] for c in range(119,123)],
            'relay_unlock':2,'second_dive_bank':4,'evacuation_seconds':90,
            'mining_yield_cells':4,'layout':variant}
