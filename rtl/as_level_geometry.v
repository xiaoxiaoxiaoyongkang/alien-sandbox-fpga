`default_nettype none
`include "as_level_layout.vh"
// Map constants drive collision and visible ladders together. No texture RAM.
(* use_dsp="no" *) module as_level_geometry(
 input wire level,input wire[8:0] px,input wire[7:0] py,
 input wire[9:0] x,y,output wire on_ladder,
 output reg ladder_valid,output reg[6:0] ladder_color,
 output wire[4:0] gem_u,gem_v,output wire[9:0] backdrop_x
);
 wire[8:0] lx[0:4];wire[7:0] lt[0:4],lb[0:4];wire[4:0] enabled,contact;
 assign lx[0]=level?`AS_B_L0_X:`AS_A_L0_X;assign lt[0]=level?`AS_B_L0_TOP:`AS_A_L0_TOP;assign lb[0]=level?`AS_B_L0_BOTTOM:`AS_A_L0_BOTTOM;assign enabled[0]=level?`AS_B_L0_EN:`AS_A_L0_EN;
 assign lx[1]=level?`AS_B_L1_X:`AS_A_L1_X;assign lt[1]=level?`AS_B_L1_TOP:`AS_A_L1_TOP;assign lb[1]=level?`AS_B_L1_BOTTOM:`AS_A_L1_BOTTOM;assign enabled[1]=level?`AS_B_L1_EN:`AS_A_L1_EN;
 assign lx[2]=level?`AS_B_L2_X:`AS_A_L2_X;assign lt[2]=level?`AS_B_L2_TOP:`AS_A_L2_TOP;assign lb[2]=level?`AS_B_L2_BOTTOM:`AS_A_L2_BOTTOM;assign enabled[2]=level?`AS_B_L2_EN:`AS_A_L2_EN;
 assign lx[3]=level?`AS_B_L3_X:`AS_A_L3_X;assign lt[3]=level?`AS_B_L3_TOP:`AS_A_L3_TOP;assign lb[3]=level?`AS_B_L3_BOTTOM:`AS_A_L3_BOTTOM;assign enabled[3]=level?`AS_B_L3_EN:`AS_A_L3_EN;
 assign lx[4]=level?`AS_B_L4_X:`AS_A_L4_X;assign lt[4]=level?`AS_B_L4_TOP:`AS_A_L4_TOP;assign lb[4]=level?`AS_B_L4_BOTTOM:`AS_A_L4_BOTTOM;assign enabled[4]=level?`AS_B_L4_EN:`AS_A_L4_EN;
 genvar g;generate for(g=0;g<5;g=g+1)begin:ladder_contacts
  assign contact[g]=enabled[g] && {1'b0,px}+10'd8>={1'b0,lx[g]} &&
   {1'b0,px}<={1'b0,lx[g]}+10'd6 && {1'b0,py}+9'd14>={1'b0,lt[g]} && py<=lb[g];
 end endgenerate
 assign on_ladder=|contact;
 integer k;reg[9:0] left,top,bottom;
 always @*begin
  ladder_valid=0;ladder_color=0;left=0;top=0;bottom=0;
  for(k=0;k<5;k=k+1)begin
   left={lx[k],1'b0};top={1'b0,lt[k],1'b0}+10'd32;bottom={1'b0,lb[k],1'b0}+10'd32;
   if(level && enabled[k] && x>=left && x<=left+10 && y>=top && y<=bottom &&
      (x==left || x==left+10 || ((y-top)&7)==0))begin
    ladder_valid=1;ladder_color=(x==left || x==left+10)?7'd74:7'd70;
   end
  end
 end
 // Existing authored backdrop includes A's ladder props. For B only, sample
 // the adjacent backdrop strip before drawing the actual new ladder layout.
 wire old_ladder=(x>=194 && x<=211 && y>=118 && y<=252) ||
  (x>=258 && x<=275 && y>=222 && y<=344) ||
  (x>=434 && x<=453 && y>=218 && y<=344) ||
  (x>=474 && x<=491 && y>=290 && y<=428);
 assign backdrop_x=(level && old_ladder)?x+10'd20:x;
 wire[9:0] sand_l=level?`AS_B_SAND_LEFT:`AS_A_SAND_LEFT;
 wire[9:0] sand_r=level?`AS_B_SAND_RIGHT:`AS_A_SAND_RIGHT;
 wire[9:0] sand_t=level?`AS_B_SAND_TOP:`AS_A_SAND_TOP;
 wire[9:0] sand_b=level?`AS_B_SAND_BOTTOM:`AS_A_SAND_BOTTOM;
 wire[9:0] water_l=level?`AS_B_WATER_LEFT:`AS_A_WATER_LEFT;
 wire[9:0] water_r=level?`AS_B_WATER_RIGHT:`AS_A_WATER_RIGHT;
 wire[9:0] water_t=level?`AS_B_WATER_TOP:`AS_A_WATER_TOP;
 wire[9:0] water_b=level?`AS_B_WATER_BOTTOM:`AS_A_WATER_BOTTOM;
 wire sand_hit=x>=sand_l && x<sand_r && y>=sand_t && y<sand_b;
 wire water_hit=x>=water_l && x<water_r && y>=water_t && y<water_b;
 wire[9:0] gem_x=sand_hit?(level?`AS_B_SAND_GEM_X:`AS_A_SAND_GEM_X):
  water_hit?(level?`AS_B_WATER_GEM_X:`AS_A_WATER_GEM_X):(level?`AS_B_START_GEM_X:`AS_A_START_GEM_X);
 wire[9:0] gem_y=sand_hit?(level?`AS_B_SAND_GEM_Y:`AS_A_SAND_GEM_Y):
  water_hit?(level?`AS_B_WATER_GEM_Y:`AS_A_WATER_GEM_Y):(level?`AS_B_START_GEM_Y:`AS_A_START_GEM_Y);
 assign gem_u=x-gem_x;assign gem_v=y-gem_y;
endmodule
`default_nettype wire
