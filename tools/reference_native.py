"""Independent zero-tolerance full-raster check, with no excluded pixels."""
import json
from PIL import Image
from ui_reference import text_pixels,overlay_index,world_label_window
from liquid_reference import liquid_index
from mission_reference import mission_index
from enemy_reference import enemy_index
from feedback_reference import feedback_rgb,scene_rgb

def check_scene(root,name,pixels):
    def words(path):return [int(v,16) for v in path.read_text().split()]
    assets=root/'assets';reports=root/'build/reports'
    bg=words(assets/'background_native.hex');pal=words(assets/'palette.hex')
    tiles=words(assets/'terrain_atlas.hex');rock=words(assets/'rock_tones.hex')
    crystal=words(assets/'crystal.hex');light=words(assets/'light.hex')
    macro=words(assets/'material_macro.hex')
    atlas=words(assets/'object_atlas.hex');font=words(assets/'font.hex')
    layout=json.loads((assets/'ui_layout.json').read_text())
    world=words(reports/(name+'_world.hex'));state=json.loads((reports/(name+'_state.json')).read_text())
    geometry=json.loads((assets/'mission_layouts.json').read_text())[(state.get('run_stats',0)>>72)&1]
    help_image=Image.open(assets/'help_cn.png').convert('1')
    ink,shadow=text_pixels(state,layout,font,list(help_image.get_flattened_data()))
    px,py,ticks=state['px'],state['py'],state['ticks'];facing=state['facing'];mode=state['mode'];aim=state['aim']
    def at(row,col):return 6 if row<0 or row>=104 or col<0 or col>=160 else world[row*160+col]&15
    def family(v):return 1 if v in (1,2,6) else v
    current=[];masks=[];ore_masks=[]
    for row in range(104):
        for col in range(160):
            value=at(row,col);ns=[at(row-1,col),at(row,col+1),at(row+1,col),at(row,col-1)]
            current.append(value);masks.append(sum((family(v)==family(value))<<i for i,v in enumerate(ns)))
            ore_masks.append(sum((v==2)<<i for i,v in enumerate(ns)))
    left=px*2-(4 if facing else 12);top=py*2+28
    cx=(px+(10 if facing else -4) if aim==0 else px+4)*2
    cy=(py+(33 if aim==2 else 12 if aim==1 else 23))*2
    pose=state['pose'];frame=8+((ticks>>2)&1) if pose==4 else 7 if pose==3 else 6 if pose==2 else 4+(ticks&1) if pose==1 else (ticks>>5)&1
    drift=(ticks>>2)&7;shift=drift>>1
    dust={(154+shift,192-drift),(308-shift,166-drift),(106+shift,344-drift),
          (410-shift,288-drift),(572+shift,256-drift),(336-shift,406-drift)}
    checked=0;bar_checked=0;errors=[];threshold=(0,2,3,1)
    # Independently predict the actual new overlay, do not mask it out.
    bar_x=max(0,min(612,px*2+8-14));bar_y=max(34,min(440,py*2+20))
    bar_fill=min(100,state['health'])*24//100
    hurt=bool(state['hurt'] and state['hurt']&2)
    for y in range(480):
        for x in range(640):
            overlay=overlay_index(x,y,state,layout,atlas,ink,shadow)
            a,b,c,d=layout['panel']
            bar_occluded=mode!=1 and a<=x<=c and b<=y<=d
            if mode in (1,3,4) and not bar_occluded and bar_x<=x<bar_x+28 and bar_y<=y<bar_y+6:bar_checked+=1
            if overlay is not None:
                got=pixels[y*640+x];expected=pal[overlay];checked+=1
                if got!=expected and len(errors)<8:errors.append({'x':x,'y':y,'overlay':True,'got':hex(got),'expected':hex(expected)})
                continue
            effect=feedback_rgb(x,y,state)
            if effect is not None:
                checked+=1;got=pixels[y*640+x]
                if got!=effect and len(errors)<8:errors.append({'x':x,'y':y,'feedback':True,'got':hex(got),'expected':hex(effect)})
                continue
            cell=((y-32)//4)*160+x//4;material=current[cell];mask=masks[cell];ore=ore_masks[cell]
            tex=tiles[(0 if material in (1,2,3,6) else (ticks>>2)&3)*256+mask*16+(y%4)*4+x%4]
            pattern=macro[(0 if material==3 else (ticks>>2)&3)*1024+(y%32)*32+x%32]
            variant=bool(state.get('run_stats',0)&(1<<72))
            old_ladder=(194<=x<=211 and 118<=y<=252) or (258<=x<=275 and 222<=y<=344) or (434<=x<=453 and 218<=y<=344) or (474<=x<=491 and 290<=y<=428)
            sample_x=x+20 if variant and old_ladder else x
            source_index=(y-32)*640+sample_x
            index=bg[source_index]
            if material in (1,2,6):
                dx=abs(x-(px*2+8));dy=abs(y-(py*2+44));gain=0
                if dx<64 and dy<64:
                    weight=light[dy*64+dx];gain=(weight>>2)+((weight&3)>threshold[(y%2)*2+x%2])
                index=64+min(11,max(0,rock[source_index]+(tex&15)-8+gain))
                if material in (1,6) and (tex&15)==11:index=74
            if material==2:
                rect=geometry['starter']
                for key in ['sand_ore','water_ore']:
                    c0,r0,c1,r1=geometry[key]
                    if c0*4<=x<(c1+1)*4 and r0*4+32<=y<(r1+1)*4+32:rect=geometry[key]
                c0,r0,c1,r1=rect;gx=(c0+c1+1)*2-16;gy=(r0+r1+1)*2+16
                gem=crystal[((y-gy)%32)*32+(x-gx)%32]&7
                index=100+gem
            elif material==3:
                index=76+(((tex>>4)&7) if ((tex>>4)&7) in (1,7) else pattern&7)
                u,v=x%4,y%4
                if ((not mask&1 and not mask&8 and u+v<2) or
                    (not mask&1 and not mask&2 and 3-u+v<2) or
                    (not mask&4 and not mask&8 and u==0 and v==3) or
                    (not mask&4 and not mask&2 and u==3 and v==3)):
                    index=bg[source_index]
            elif material in (4,5):index=liquid_index(material,mask,x,y,ticks,pattern,bg[source_index])
            elif material==7:index=99 if ((x^y^((ticks>>1)&7))&3)==0 else 96
            elif material==8:index=58
            elif material==9:index=126 if (x+y)%4==0 else 119
            elif material==0:
                halo=((ore&1) and y%4<2) or ((ore&2) and x%4>=2) or ((ore&4) and y%4>=2) or ((ore&8) and x%4<2)
                edge=((ore&1) and y%4==0) or ((ore&2) and x%4==3) or ((ore&4) and y%4==3) or ((ore&8) and x%4==0)
                if halo:index=101 if edge else 100
            if material==0 and variant:
                for ladder_x,ladder_top,ladder_bottom in geometry['ladders']:
                    rail_left=ladder_x*2;rail_top=ladder_top*2+32;rail_bottom=ladder_bottom*2+32
                    if rail_left<=x<=rail_left+10 and rail_top<=y<=rail_bottom and (x in (rail_left,rail_left+10) or (y-rail_top)%8==0):index=74 if x in (rail_left,rail_left+10) else 70
            marker=mission_index(x,y,state)
            if marker is not None:index=marker
            if world_label_window(x,y,mode):
                key=y*640+x
                if key in shadow:index=108
                if key in ink:index=ink[key]
            bug=enemy_index(x,y,state.get('enemies',0))
            if bug is not None:index=bug
            if left<=x<left+32 and top<=y<top+40:
                ax=x-left;ay=y-top;obj=atlas[frame*1280+ay*32+(ax if facing else 31-ax)]
                if obj:index=119 if hurt else obj
            got=pixels[y*640+x];expected=scene_rgb(pal[index],state);checked+=1
            if got!=expected and len(errors)<6:errors.append({'x':x,'y':y,'type':material,'mask':mask,'got':hex(got),'expected':hex(expected)})
    if errors:raise ValueError(name+' native scene reference mismatch: '+str(errors))
    if checked!=307200:raise ValueError('Full-frame reference must check exactly every pixel')
    return {'pixels':checked,'excluded_pixels':0,'text_ink_pixels':len(ink),'overhead_hp_pixels':bar_checked,'color_tolerance':0,'world_snapshot':name+'_world.hex'}
