`timescale 1ns/1ps
module tb_liquid_surface;
 reg clk=0;always #5 clk=~clk;reg rst=1;
 reg[9:0] x=0,y=0;reg[31:0] ticks=0;reg[3:0] material=4,mask=0;
 wire[11:0] rgb;wire hs,vs,de;
 reg[71:0] cases[0:4095];reg[11:0] expected;integer i;
 as_renderer dut(clk,rst,x,y,1'b1,1'b1,1'b1,1'b1,material,mask,4'd0,
  9'd40,8'd18,1'b1,7'd100,7'd100,7'd100,8'd0,4'd0,3'd0,3'd1,2'd0,7'd0,3'd0,ticks,rgb,hs,vs,de, 64'd0,64'd0);
 initial begin
  $readmemh("build/reports/liquid_cases.hex",cases);
  repeat(4)@(negedge clk);rst=0;
  for(i=0;i<4096;i=i+1)begin
   @(negedge clk);{material,mask,x,y,ticks,expected}=cases[i];
   repeat(4)@(posedge clk);#1;
   if(rgb!==expected || {hs,vs,de}!==3'b111)$fatal(1,"liquid pixel %0d mat=%0d mask=%0d at %0d,%0d t=%0d got=%h expected=%h",i,material,mask,x,y,ticks,rgb,expected);
  end
  $display("LIQUID_SURFACE_PASS pixels=4096 masks=16 phases=8 materials=2");$finish;
 end
endmodule
