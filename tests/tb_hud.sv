`timescale 1ns/1ps
module tb_hud;
 reg clk=0;always #5 clk=~clk;reg rst=1;reg[9:0] x=0,y=0;reg[31:0] ticks=0;reg[2:0] tool=0;
 wire[11:0] rgb;wire hs,vs,de;integer i;reg[11:0] pal[0:127];reg[6:0] health=100;reg[63:0] stats=0;
 as_renderer dut(clk,rst,x,y,1'b1,1'b1,1'b1,1'b1,4'd0,4'd0,4'd0,
  9'd40,8'd18,1'b1,7'd100,7'd10,health,8'd0,4'd3,tool,3'd1,2'd0,7'd90,3'd0,ticks,rgb,hs,vs,de,stats,64'd0);
 task pixel(input integer xx,yy,input[11:0] expected);begin
  @(negedge clk);x=xx;y=yy;repeat(4)@(posedge clk);#1;
  if(rgb!==expected)$fatal(1,"HUD native pixel %0d,%0d got %h expected %h",xx,yy,rgb,expected);
 end endtask
 initial begin
  $readmemh("assets/palette.hex",pal);repeat(3)@(negedge clk);rst=0;
  pixel(242,8,pal[126]);ticks=16;pixel(242,8,pal[119]);pixel(192,8,pal[127]);
  pixel(224,38,pal[0]);pixel(226,38,pal[127]);pixel(224,40,pal[127]);pixel(234,39,pal[108]);
  pixel(368,38,pal[127]);pixel(378,38,pal[0]);pixel(380,38,pal[0]);
  pixel(208,466,pal[108]);stats[7:4]=4;pixel(208,466,pal[92]);
  for(i=0;i<6;i=i+1)begin tool=i;pixel(8+36*i,450,pal[123]);pixel(41+36*i,468,pal[123]);pixel(8+36*((i+1)%6),450,pal[110]);end
  pixel(220,449,pal[0]);pixel(639,479,pal[0]);tool=0;pixel(97,460,pal[91]);
  pixel(324,454,pal[127]);pixel(328,454,pal[0]);pixel(336,454,pal[0]);pixel(338,454,pal[127]);pixel(376,454,pal[127]);
  health=29;ticks=16;pixel(374,454,pal[119]);ticks=0;pixel(374,454,pal[126]);
  // A real frame boundary, rather than forcing the renderer's flash state.
  repeat(3)begin @(negedge clk);x=0;y=0;@(negedge clk);x=1;y=0;end
  pixel(1,40,pal[119]);
  $display("HUD_PASS native_icons power_blink store_banner shadow six_tool_slots hp_digits damage_flash");$finish;
 end
endmodule
