`timescale 1ns/1ps
`include "as_config.vh"
module tb_input_safety;
 reg clk=0;always #5 clk=~clk;reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
 wire[14:0] addr;wire we,busy,restart,facing,ground;wire[7:0] data,py,ore;wire[8:0] px;
 wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;wire[1:0] aim,activity;
 wire[31:0] ticks;wire[63:0] stats;wire[15:0] cycles;reg[7:0] ram[0:`AS_WORLD_N-1];integer i,n,origin;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose,stats,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)ram[addr]<=data;end
 task send(input[7:0] c);begin @(negedge clk);cv=1;cmd=c;@(negedge clk);cv=0;end endtask
 task step;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1200)$fatal(1,"input safety timeout");end repeat(2)@(negedge clk);end endtask
 initial begin
  for(i=0;i<`AS_WORLD_N;i=i+1)ram[i]=(i/160>=16)?6:0;
  repeat(4)@(negedge clk);rst=0;send("e");repeat(15)step;
  origin=px;send("a");repeat(20)step;
  if(px!=origin-6 || activity!=0)$fatal(1,"missing host input did not expire within two ticks");
  origin=px;repeat(40)step;if(px!=origin)$fatal(1,"stale direction survived disconnect");
  // One material cell = four screen pixels. A 12px tap must stop at it.
  for(i=0;i<16;i=i+1)ram[i*160+25]=1;
  dut.px=40;dut.py=18;dut.vy=0;dut.grounded=1;
  repeat(50)begin send("d");step;end
  if(px!=42)$fatal(1,"crossed one-cell wall x=%0d",px);
  send("x");origin=px;repeat(10)step;if(px!=origin)$fatal(1,"explicit stop left movement");
  $display("INPUT_SAFETY_PASS lease_expiry_ticks=2 tap_screen_pixels=12 wall_screen_pixels=4 no_tunneling no_stale_direction");$finish;
 end
endmodule
