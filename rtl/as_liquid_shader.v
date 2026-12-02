`default_nettype none
// Palette-only surface reconstruction. Occupancy/flow comes from world RAM.
// Combinational inside renderer stage 2; no new scan pipeline stage or DSP.
module as_liquid_shader(
 input wire[3:0] material,mask,input wire[9:0] x,y,input wire[31:0] ticks,
 input wire[11:0] macro_tex,input wire[5:0] background,
 output reg[6:0] index
);
 // Smooth value noise, evaluated with fixed shift/add weights (no DSP).
 function[3:0] noise_hash;
  input[4:0] ix,iy;reg[7:0] z;
  begin
   z={iy[1:0],ix,1'b0}^{ix[1:0],iy,1'b1};
   z=z^(z<<3);z=z+{z[3:0],z[7:4]}+8'h59;
   noise_hash=z[7:4]^z[3:0];
  end
 endfunction
 function[7:0] blend;
  input[5:0] a,b;input[1:0] q;
  begin
   case(q)
    0:blend={a,2'd0};
    1:blend=({2'd0,a}<<1)+{2'd0,a}+{2'd0,b};
    2:blend=({2'd0,a}+{2'd0,b})<<1;
    3:blend={2'd0,a}+({2'd0,b}<<1)+{2'd0,b};
   endcase
  end
 endfunction
 wire lava=(material==5);
 wire[7:0] flow_x=x[7:0]+(lava?{3'd0,ticks[8:4]}:{3'd0,ticks[7:3]});
 wire[7:0] flow_y=y[7:0]-(lava?{4'd0,ticks[9:6]}:{4'd0,ticks[8:5]});
 wire[4:0] nx=flow_x[7:3],ny=flow_y[7:3];
 wire[7:0] row0=blend({2'd0,noise_hash(nx,ny)},{2'd0,noise_hash(nx+5'd1,ny)},flow_x[2:1]);
 wire[7:0] row1=blend({2'd0,noise_hash(nx,ny+5'd1)},{2'd0,noise_hash(nx+5'd1,ny+5'd1)},flow_x[2:1]);
 wire[7:0] smooth_value=blend(row0[5:0],row1[5:0],flow_y[2:1]);
 wire[3:0] heat=smooth_value[7:4];
 wire[3:0] ripple=x[3:0]+{1'b0,ticks[4:2]};
 wire top=!mask[0],east=!mask[1],bottom=!mask[2],west=!mask[3];
 // Geometry follows occupancy only. Animated edge cuts used to make a still
 // surface alternately disappear/reappear, which looked like jumping grains.
 wire cut=(top && west && x[1:0]==0 && y[1:0]==0) ||
  (top && east && x[1:0]==3 && y[1:0]==0) ||
  (top && bottom && west && x[1:0]==0 && y[1:0]==3) ||
  (top && bottom && east && x[1:0]==3 && y[1:0]==3);
 always @*begin
  if(lava)begin
   // Irregular advecting crust and branching hot contours, without a tile ring.
   index=(heat<4)?7'd92:(heat<6)?7'd93:(heat==6)?7'd98:(heat<10)?7'd95:(heat<13)?7'd96:7'd97;
   if((west && x[1:0]==0)||(east && x[1:0]==3))index=96;
   if(top && y[1:0]<2)index=y[0]?7'd96:7'd98;
  end else begin
   index=7'd86;
   if(heat<5)index=85;
   if(heat>10 && y[1:0]==1)index=89;
   if((west && x[1:0]==0)||(east && x[1:0]==3))index=88;
   if(top && y[1:0]<2)index=y[0]?7'd89:7'd91;
  end
  if(cut)index={1'b0,background};
 end
endmodule
`default_nettype wire
