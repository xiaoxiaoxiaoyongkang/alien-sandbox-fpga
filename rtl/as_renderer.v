`default_nettype none
`include "as_config.vh"
`include "as_ui_layout.vh"
`ifndef ASSET_ROOT
`define ASSET_ROOT "assets/"
`endif
(* use_dsp="no" *) module as_renderer(
 input wire clk,rst,input wire[9:0] x,y,input wire de,hs,vs,ready,
 input wire[3:0] cell_type,neighbours,ore_neighbours,
 input wire[8:0] px,input wire[7:0] py,input wire facing,
 input wire[6:0] oxygen,energy,health,input wire[7:0] ore,input wire[3:0] fuel,
 input wire[2:0] tool,mode,input wire[1:0] aim,input wire[6:0] notice_ticks,
 input wire[2:0] actor_pose,input wire[31:0] ticks,
 output reg[11:0] rgb,output reg out_hs,out_vs,out_de,
 input wire[159:0] run_stats,input wire[63:0] enemies
);
 wire[8:0] lx=x[9:1];wire[7:0] ly=y[8:1];
 wire scene=de && y>=32 && y<448 && x<640;
 wire[9:0] backdrop_x;wire[4:0] gem_x,gem_y;
 wire ladder_now;wire[6:0] ladder_color_now;
 as_level_geometry level_geometry(.level(run_stats[72]),.px(px),.py(py),.x(x),.y(y),
  .on_ladder(),.ladder_valid(ladder_now),.ladder_color(ladder_color_now),
  .gem_u(gem_x),.gem_v(gem_y),.backdrop_x(backdrop_x));
 wire[18:0] by={9'd0,(y-10'd32)};
 wire[18:0] bg_addr=scene?((by<<9)+(by<<7)+{9'd0,backdrop_x}):19'd0;
 // 4096 x 9 fits one RAMB36: background color and painted rock surface share
 // the same read/address without another full-resolution texture memory.
 wire[8:0] scene_q;wire[5:0] bg_q=scene_q[5:0];
 as_banked_memory #(.DATA_BITS(9),.ADDR_BITS(19),.DEPTH(`AS_SCENE_PIXELS),.INIT_PREFIX("scene_"))
  background_storage(.clk(clk),.a_addr(bg_addr),.a_we(1'b0),.a_data(9'd0),.a_q(scene_q),.b_addr(19'd0),.b_q());
 (* rom_style="block" *) reg[15:0] font[0:1023];
 (* rom_style="block" *) reg[19:0] terrain[0:1023];
 (* rom_style="block" *) reg[11:0] material_macro[0:4095];
 (* rom_style="block" *) reg[3:0] masonry[0:4095],crystal[0:1023],light[0:4095];
 reg[11:0] palette[0:127];
 (* rom_style="block" *) reg [0:0] help_bits[0:32767];
 wire help_valid=(mode==0 || mode==4) && x>=64 && x<576 && y>=128 && y<384;
 wire[6:0] help_row=(y-10'd128)>>1;
 wire[7:0] help_col=(x-10'd64)>>1;
 wire[14:0] help_addr={help_row,help_col};
 reg help_q,help1;
 initial begin
  $readmemh({`ASSET_ROOT,"font.hex"},font);$readmemh({`ASSET_ROOT,"palette.hex"},palette);
  $readmemh({`ASSET_ROOT,"terrain_atlas.hex"},terrain);$readmemh({`ASSET_ROOT,"masonry.hex"},masonry);
  $readmemh({`ASSET_ROOT,"material_macro.hex"},material_macro);
  $readmemh({`ASSET_ROOT,"crystal.hex"},crystal);$readmemh({`ASSET_ROOT,"light.hex"},light);
  $readmemh({`ASSET_ROOT,"help_cn.hex"},help_bits);
 end
 function[2:0] slot_at;input[8:0] q;begin
  if(q<22)slot_at=0;else if(q<40)slot_at=1;else if(q<58)slot_at=2;else if(q<76)slot_at=3;else if(q<94)slot_at=4;else slot_at=5;
 end endfunction
 function[8:0] slot_start;input[2:0] s;begin
  case(s)0:slot_start=4;1:slot_start=22;2:slot_start=40;3:slot_start=58;4:slot_start=76;default:slot_start=94;endcase
 end endfunction
 wire[2:0] raw_slot=slot_at(lx);wire[8:0] raw_left=slot_start(raw_slot);
 wire icon_valid=de && y>=452 && y<476 && x>=({raw_left,1'b0}+10'd8) && x<({raw_left,1'b0}+10'd32) && lx<112;
 wire[1:0] hud_slot=(x>=488)?2'd3:(x>=328)?2'd2:(x>=168)?2'd1:2'd0;
 wire[9:0] hud_left=(hud_slot==3)?10'd488:(hud_slot==2)?10'd328:(hud_slot==1)?10'd168:10'd8;
 wire hud_icon=de && y>=6 && y<22 && x>=hud_left && x<hud_left+16;
 wire[3:0] frame=(actor_pose==4)?4'd8+{3'd0,ticks[2]}:(actor_pose==3)?4'd7:(actor_pose==2)?4'd6:
  (actor_pose==1)?4'd4+{3'd0,ticks[0]}:{3'd0,ticks[5]};
 wire[9:0] actor_offset=facing?10'd4:10'd12;
 wire[9:0] actor_x={px,1'b0};wire[9:0] actor_y={1'b0,py,1'b0}+10'd28;
 wire sprite_valid=scene && x+actor_offset>=actor_x && x+actor_offset<actor_x+32 && y>=actor_y && y<actor_y+40;
 wire[4:0] spx=x+actor_offset-actor_x;wire[5:0] spy=y-actor_y;
 wire[14:0] frame_wide={11'd0,frame},slot_wide={12'd0,raw_slot};
 wire[14:0] icon_y={5'd0,y}-15'd452,icon_x={5'd0,x}-({6'd0,raw_left}<<1)-15'd8;
 wire[14:0] hud_y={5'd0,y}-15'd6,hud_x={5'd0,x}-{5'd0,hud_left};
 wire[14:0] obj_addr=hud_icon?(15'd16256+({13'd0,hud_slot}<<8)+(hud_y<<4)+hud_x):
  icon_valid?(15'd12800+(slot_wide<<9)+(slot_wide<<6)+(icon_y<<4)+(icon_y<<3)+icon_x):
  sprite_valid?((frame_wide<<10)+(frame_wide<<8)+({9'd0,spy}<<5)+(facing?{10'd0,spx}:{10'd0,(5'd31-spx)})):15'd0;
 wire[6:0] object_q;
 as_banked_memory #(.DATA_BITS(7),.DEPTH(`AS_ACTOR_WORDS),.INIT_PREFIX("actor_"))
  actor_storage(.clk(clk),.a_addr(obj_addr),.a_we(1'b0),.a_data(7'd0),.a_q(object_q),.b_addr(15'd0),.b_q());
 wire[10:0] light_x={1'b0,px,1'b0}+11'd8,light_y={2'd0,py,1'b0}+11'd44;
 wire[10:0] light_dx=({1'b0,x}>light_x)?({1'b0,x}-light_x):(light_x-{1'b0,x});
 wire[10:0] light_dy=({1'b0,y}>light_y)?({1'b0,y}-light_y):(light_y-{1'b0,y});
 wire[2:0] drift=ticks[4:2];
 wire dust_raw=(x==154+drift[2:1] && y==192-drift) || (x==308-drift[2:1] && y==166-drift) ||
  (x==106+drift[2:1] && y==344-drift) || (x==410-drift[2:1] && y==288-drift) ||
  (x==572+drift[2:1] && y==256-drift) || (x==336-drift[2:1] && y==406-drift);
 wire[6:0] ch;wire[2:0] font_row,font_col;
 wire font_valid,font_sub_x,font_sub_y;
 as_ui_text ui_text(x,y,oxygen,energy,health,ore,fuel,tool,mode,aim,notice_ticks,
  ch,font_row,font_col,font_valid,font_sub_x,font_sub_y,run_stats);
 reg[15:0] glyph_q;reg[19:0] terrain_q;reg[11:0] macro_q;reg[3:0] masonry_q,crystal_q,light_q;
 reg[9:0] x1,y1;wire[8:0] lx1=x1[9:1];wire[7:0] ly1=y1[8:1];
 reg[3:0] type1,ore1,sand_mask1;reg de1,hs1,vs1,scene1,sprite1,icon1,hud1,font1,ready1,light_valid1,dust1;
 reg[2:0] fc1;reg sub_x1,sub_y1;
 reg ladder1;reg[6:0] ladder_color1;
 reg world_label1;
 function[1:0] threshold;input[1:0] p;begin case(p)0:threshold=0;1:threshold=2;2:threshold=3;default:threshold=1;endcase end endfunction
 wire[2:0] light_gain=light_valid1?({1'b0,light_q[3:2]}+((light_q[1:0]>threshold({y1[0],x1[0]}))?3'd1:3'd0)):3'd0;
 reg signed[6:0] level;
 reg[6:0] base_index,overlay_index;
 reg overlay_enable;
 reg[2:0] shadow_col;
 reg[7:0] shadow_row;
 reg shadow_bit,ink_bit;
 reg[2:0] slot;reg[9:0] left;
 reg signed[10:0] cursor_x,cursor_y;
 wire halo=(ore1[0] && y1[1:0]<2)||(ore1[1] && x1[1:0]>=2)||(ore1[2] && y1[1:0]>=2)||(ore1[3] && x1[1:0]<2);
 wire halo_edge=(ore1[0] && y1[1:0]==0)||(ore1[1] && x1[1:0]==3)||(ore1[2] && y1[1:0]==3)||(ore1[3] && x1[1:0]==0);
 reg[6:0] previous_health;reg[3:0] hurt_flash;
 // 28x6 native-pixel bar, centered on the collision body (not facing).
 // Keep it in the scene at the top/bottom and clamp at both screen edges.
 wire[10:0] hp_center={1'b0,px,1'b0}+11'd8;
 wire[9:0] hp_left=(hp_center<14)?10'd0:(hp_center>626)?10'd612:hp_center-11'd14;
 wire[9:0] hp_top=(actor_y<42)?10'd34:(actor_y>448)?10'd440:actor_y-10'd8;
 wire[6:0] hp_clamped=(health>100)?7'd100:health;
 wire[12:0] hp_scaled=({6'd0,hp_clamped}<<4)+({6'd0,hp_clamped}<<3);
 wire[4:0] hp_width=hp_scaled/13'd100;
 wire hp_visible=scene1 && (mode==1 || mode==3 || mode==4) &&
  (mode==1 || x1<`AS_UI_PANEL_LEFT || x1>`AS_UI_PANEL_RIGHT || y1<`AS_UI_PANEL_TOP || y1>`AS_UI_PANEL_BOTTOM) &&
  x1>=hp_left && x1<hp_left+28 && y1>=hp_top && y1<hp_top+6;
 always @(posedge clk)begin
  if(rst)begin previous_health<=100;hurt_flash<=0;end
  else if(x==0 && y==0)begin
   previous_health<=health;
   if(mode!=1)hurt_flash<=0;
   else if(health<previous_health)hurt_flash<=12;
   else if(hurt_flash!=0)hurt_flash<=hurt_flash-1'b1;
  end
 end
 wire[6:0] liquid_index;
 wire enemy_pixel;wire[6:0] enemy_color;
 as_enemy_sprite creatures(x1,y1,enemies,enemy_pixel,enemy_color);
 wire mission_marker;wire[6:0] mission_color;
 as_mission_markers markers(x1,y1,run_stats[7:4],run_stats[53],run_stats[40:32],run_stats[48:41],(run_stats[150]?4'd0:run_stats[52:49]),ticks,mission_marker,mission_color);
 as_liquid_shader liquid_shader(type1,sand_mask1,x1,y1,ticks,macro_q,bg_q,liquid_index);
 always @*begin
  level=$signed({4'd0,scene_q[8:6]})+$signed({3'd0,terrain_q[3:0]})-7'sd8+$signed({4'd0,light_gain});
  base_index={1'b0,bg_q};
  if(scene1)begin
   case(type1)
    1,6:base_index=7'd64+((level<0)?7'd0:(level>11)?7'd11:{3'd0,level[3:0]});
    2:base_index=(crystal_q==0)?7'd100:7'd100+{4'd0,crystal_q[2:0]};
    3:base_index=7'd76+((terrain_q[6:4]==7 || terrain_q[6:4]==1)?{4'd0,terrain_q[6:4]}:{4'd0,macro_q[2:0]});
    4,5:base_index=liquid_index;
    7:base_index=((x1^y1^ticks[3:1])&3)==0?7'd99:7'd96;
    8:base_index=7'd58;
    9:base_index=((x1+y1)&3)==0?7'd126:7'd119;
    default:begin
     if(halo)base_index=halo_edge?7'd101:7'd100;
     // Ambient specks are not material particles; keep the playable scene
     // spatially stable instead of painting moving grit over still terrain.
    end
   endcase
   // Walkable surfaces get one continuous bright rim. The rock body keeps
   // the painted texture; background mountains never receive this marker.
   if((type1==1 || type1==6) && terrain_q[3:0]==11)base_index=74;
  end
  // Reconstruct exposed granular corners inside the 4x4 simulation cell.
  // No time-varying edge noise: settled surfaces remain visually stationary.
  if(scene1 && type1==3 &&
    (     (!sand_mask1[0] && !sand_mask1[3] && ({1'b0,x1[1:0]}+{1'b0,y1[1:0]}<2)) ||
     (!sand_mask1[0] && !sand_mask1[1] && ({1'b0,(2'd3-x1[1:0])}+{1'b0,y1[1:0]}<2)) ||
     (!sand_mask1[2] && !sand_mask1[3] && x1[1:0]==0 && y1[1:0]==3) ||
     (!sand_mask1[2] && !sand_mask1[1] && x1[1:0]==3 && y1[1:0]==3)))base_index={1'b0,bg_q};
  if(scene1 && type1==0 && ladder1)base_index=ladder_color1;
  if(scene1 && mission_marker)base_index=mission_color;
  // Wayfinding text belongs to the world layer, below the actor and HP bar.
  if(scene1 && world_label1 && shadow_bit)base_index=108;
  if(scene1 && world_label1 && ink_bit)base_index=127;
  if(scene1 && enemy_pixel)base_index=enemy_color;
  if(sprite1 && object_q!=0)base_index=(hurt_flash!=0 && hurt_flash[1])?7'd119:object_q;
 end
 wire feedback_valid;wire[11:0] feedback_color;
 as_game_feedback feedback(x1,y1,px,py,facing,aim,tool,mode,oxygen,fuel,ticks,run_stats,feedback_valid,feedback_color);
 always @*begin
  shadow_col=sub_x1?fc1:(fc1-3'd1);shadow_row=sub_y1?glyph_q[7:0]:glyph_q[15:8];
  shadow_bit=font1 && (fc1!=0 || sub_x1) && shadow_col<5 && shadow_row[4-shadow_col];
  ink_bit=font1 && fc1<5 && glyph_q[4-fc1];
  overlay_enable=0;overlay_index=0;slot=slot_at(lx1);left={slot_start(slot),1'b0};
  if(y1<32)begin
   overlay_enable=1;overlay_index=(y1==31)?7'd110:7'd0;
   if((x1==159 || x1==319 || x1==479) && y1>3 && y1<28)overlay_index=110;
   if(y1>=27 && y1<29 && x1>=8 && x1<108 && x1<8+oxygen)overlay_index=oxygen>30?7'd123:7'd119;
   if(hud1 && object_q!=0)overlay_index=object_q;
  end
  if(y1>=448)begin overlay_enable=1;overlay_index=(y1==448)?7'd110:7'd0;end
  if(mode!=2 && mode!=3 && y1>=450 && y1<=477 && x1>=8 && x1<224)begin
   overlay_enable=1;overlay_index=0;
   if(y1==450 || y1==477 || x1==left || x1==left+33)overlay_index=(slot==tool)?7'd123:7'd110;
   else if(icon1 && object_q!=0)overlay_index=(slot==5 && run_stats[7:4]<4)?7'd108:object_q;
  end
  if(mode!=1 && x1>=`AS_UI_PANEL_LEFT && x1<=`AS_UI_PANEL_RIGHT && y1>=`AS_UI_PANEL_TOP && y1<=`AS_UI_PANEL_BOTTOM)begin
   overlay_enable=1;overlay_index=(x1==`AS_UI_PANEL_LEFT || x1==`AS_UI_PANEL_RIGHT || y1==`AS_UI_PANEL_TOP || y1==`AS_UI_PANEL_BOTTOM)?7'd110:7'd0;
  end
  if(mode==1 && (notice_ticks!=0 || |run_stats[1:0]) && x1>=216 && x1<424 && y1>=34 && y1<56)begin overlay_enable=1;overlay_index=0;end
  if(shadow_bit && !world_label1)begin overlay_enable=1;overlay_index=108;end
  if(ink_bit && !world_label1)begin
   overlay_enable=1;overlay_index=127;
   if(energy<20 && x1>=240 && x1<288 && y1>=8 && y1<24)overlay_index=ticks[4]?7'd119:7'd126;
   if(health<=30 && x1>=324 && x1<408 && y1>=454 && y1<470)overlay_index=ticks[4]?7'd119:7'd126;
  end
  if(help1 && help_q)begin overlay_enable=1;overlay_index=127;end
  // Draw last so the fuel notice/cursor never hides the player's health.
  if(hp_visible)begin
   overlay_enable=1;overlay_index=0;
   if(x1==hp_left || x1==hp_left+27 || y1==hp_top || y1==hp_top+5)
    overlay_index=(hurt_flash!=0 && hurt_flash[1])?7'd119:(health<=30 && ticks[4])?7'd119:7'd127;
   else if(x1>=hp_left+2 && x1<hp_left+26 && y1>=hp_top+2 && y1<hp_top+4)begin
    overlay_index=7'd108;
    if(x1<hp_left+2+hp_width)
     overlay_index=(hurt_flash!=0 && hurt_flash[1])?7'd127:(health<=30)?(ticks[4]?7'd119:7'd126):(health<=50)?7'd126:7'd123;
   end
  end
  if(hurt_flash!=0 && hurt_flash[1] && scene1 && (x1<3 || x1>=637 || y1<35 || y1>=445))begin overlay_enable=1;overlay_index=119;end
  if(!ready1)begin overlay_enable=1;overlay_index=0;end
 end
 reg[6:0] base2,overlay2;reg overlay_enable2,hs2,vs2,de2,feedback2,scene2;
 reg[11:0] feedback_color2;
 function[11:0] scene_palette(input[11:0] c,input variant,alarm);reg[3:0] r,g,b;begin
  r=c[11:8];g=c[7:4];b=c[3:0];
  // Both maps share the approved palette. Layout is their primary identity.
  if(alarm)begin r=(r<13)?r+2:15;g=g>>1;b=b>>1;end
  scene_palette={r,g,b};end endfunction
 always @(posedge clk)begin
  glyph_q<=font[{ch[6:0],font_row}];terrain_q<=terrain[{((cell_type==1 || cell_type==2 || cell_type==3 || cell_type==6)?2'd0:ticks[3:2]),neighbours,y[1:0],x[1:0]}];
  help_q<=help_bits[help_valid?help_addr:15'd0];help1<=help_valid;
  macro_q<=material_macro[{((cell_type==3)?2'd0:ticks[3:2]),y[4:0],x[4:0]}];
  masonry_q<=masonry[{y[5:0],x[5:0]}];crystal_q<=crystal[{gem_y,gem_x}];light_q<=light[{light_dy[5:0],light_dx[5:0]}];
  x1<=x;y1<=y;type1<=cell_type;sand_mask1<=neighbours;ore1<=ore_neighbours;de1<=de;hs1<=hs;vs1<=vs;
  ladder1<=ladder_now;ladder_color1<=ladder_color_now;
  world_label1<=mode==1 && ((x>=32 && x<104 && y>=116 && y<132) ||
   (x>=280 && x<352 && y>=248 && y<264) || (x>=504 && x<576 && y>=376 && y<392));
  scene1<=scene;sprite1<=sprite_valid;icon1<=icon_valid;hud1<=hud_icon;font1<=font_valid;fc1<=font_col;sub_x1<=font_sub_x;sub_y1<=font_sub_y;ready1<=ready;
  light_valid1<=(light_dx<64 && light_dy<64);dust1<=dust_raw;
  feedback2<=feedback_valid;feedback_color2<=feedback_color;scene2<=scene1;
  base2<=base_index;overlay2<=overlay_index;overlay_enable2<=overlay_enable;hs2<=hs1;vs2<=vs1;de2<=de1;
  if(rst)begin rgb<=0;out_hs<=1;out_vs<=1;out_de<=0;de1<=0;hs1<=1;vs1<=1;de2<=0;hs2<=1;vs2<=1;end
  else begin rgb<=de2?(overlay_enable2?palette[overlay2]:feedback2?feedback_color2:scene_palette(palette[base2],scene2 && run_stats[72],scene2 && run_stats[64] && ticks[3])):12'd0;out_hs<=hs2;out_vs<=vs2;out_de<=de2;end
 end
endmodule
`default_nettype wire
