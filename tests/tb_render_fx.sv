`timescale 1ns/1ps
`include "as_config.vh"
module tb_render_fx;
 reg clk=0;always #5 clk=~clk;reg rst=1;reg[9:0] x=0,y=0;reg[8:0] px=40;reg[7:0] py=18;
 reg[3:0] cell_type=1,mask=15,ore_mask=0;reg[1:0] aim=0;reg[2:0] pose=0;reg facing=1;reg[31:0] ticks=0;
 wire[11:0] rgb;wire hs,vs,de;
 reg[11:0] pal[0:127];reg[19:0] terrain[0:1023];reg[3:0] bricks[0:4095],light[0:4095];
 reg[11:0] macro_tex[0:4095];integer m;reg[5:0] bg[0:`AS_SCENE_PIXELS-1];
 reg[2:0] rock[0:`AS_SCENE_PIXELS-1];
 reg[6:0] actor[0:`AS_ACTOR_WORDS-1];integer i,j,k,xx,yy,addr,lev,delta,gain,frames=0;reg[6:0] expected_index;
 as_renderer dut(clk,rst,x,y,1'b1,1'b1,1'b1,1'b1,cell_type,mask,ore_mask,
  px,py,facing,7'd100,7'd100,7'd100,8'd0,4'd3,3'd0,3'd1,aim,7'd0,pose,ticks,rgb,hs,vs,de, 64'd0,64'd0);
 task pixel(input integer xx,yy,input[11:0] expected);begin
  @(negedge clk);x=xx;y=yy;repeat(4)@(posedge clk);#1;
  if(rgb!==expected)$fatal(1,"native FX pixel %0d,%0d got %h expected %h",xx,yy,rgb,expected);
 end endtask
 initial begin
  $readmemh("assets/palette.hex",pal);$readmemh("assets/terrain_atlas.hex",terrain);$readmemh("assets/material_macro.hex",macro_tex);
  $readmemh("assets/masonry.hex",bricks);$readmemh("assets/light.hex",light);$readmemh("assets/object_atlas.hex",actor);
  $readmemh("assets/rock_tones.hex",rock);$readmemh("assets/background_native.hex",bg);
  repeat(3)@(negedge clk);rst=0;
  for(i=0;i<16;i=i+1)begin
   mask=i;
   for(j=0;j<4;j=j+1)begin
    xx=400+j;yy=280;addr=i*16+j;lev=rock[(yy-32)*640+xx]+(terrain[addr]&15)-8;lev=lev<0?0:lev>11?11:lev;
    cell_type=1;pixel(xx,yy,pal[(terrain[addr]&15)==11?74:64+lev]);m=macro_tex[(yy%32)*32+xx%32];cell_type=3;pixel(xx,yy,(!mask[0] && ((!mask[3] && j<2)||(!mask[1] && j>1)))?pal[bg[(yy-32)*640+xx]]:pal[76+((((terrain[addr]>>4)&7)==7 || ((terrain[addr]>>4)&7)==1)?((terrain[addr]>>4)&7):(m&7))]);
    // Water/lava output is checked by tb_liquid_surface across 4096 pixels.
   end
  end
  cell_type=3;
  for(i=0;i<16;i=i+1)begin
   mask=i;
   for(j=0;j<16;j=j+1)begin
    xx=400+j%4;yy=280+j/4;addr=i*16+j;m=macro_tex[(yy%32)*32+xx%32];
    expected_index=76+((((terrain[addr]>>4)&7)==7 || ((terrain[addr]>>4)&7)==1)?((terrain[addr]>>4)&7):(m&7));
    if((!mask[0] && !mask[3] && j%4+j/4<2) || (!mask[0] && !mask[1] && 3-j%4+j/4<2) ||
       (!mask[2] && !mask[3] && j%4==0 && j/4==3) || (!mask[2] && !mask[1] && j%4==3 && j/4==3))expected_index=bg[(yy-32)*640+xx];
    pixel(xx,yy,pal[expected_index]);
   end
  end
  cell_type=1;mask=15;px=186;py=116;
  gain=light[4*64+20]>>2; // native pixel (400,280), Bayer threshold zero
  if((light[4*64+20]&3)>0)gain=gain+1;
   lev=rock[(280-32)*640+400]+(terrain[15*16]&15)-8+gain;lev=lev>11?11:lev<0?0:lev;
  pixel(400,280,pal[64+lev]);
  cell_type=0;px=270;py=180;ticks=0;pixel(154,192,pal[bg[(192-32)*640+154]]);ticks=4;pixel(154,191,pal[bg[(191-32)*640+154]]);
  ore_mask=1;pixel(404,280,pal[101]);ore_mask=0;
  // Native atlas pose and facing pixels checked against independently loaded asset words.
  px=40;py=18;cell_type=0;aim=2;
  for(i=0;i<10;i=i+1)begin
   if(i<2)begin pose=0;ticks=i*32;end else if(i<6)begin pose=1;ticks=(i-2)*4;end
   else if(i<8)begin pose=i==6?2:3;ticks=0;end else begin pose=4;ticks=(i-8)*4;end
   for(k=0;k<2;k=k+1)begin
    facing=!k;
    for(j=0;j<1280;j=j+1)if(actor[i*1280+j]!=0)begin
     xx=80-(facing?4:12)+(facing?(j%32):(31-j%32));yy=64+j/32;
     // Cursor is outside the helmet/backpack test band.
     if(j/32<16)pixel(xx,yy,pal[actor[i*1280+j]]);
    end
   end
   frames=frames+1;
  end
  $display("RENDER_FX_PASS autotile_variants=16 radial_light live_ore_halo native_actor_frames=%0d mirrored_alignment sand_surface_pixels=256",frames);$finish;
 end
endmodule
