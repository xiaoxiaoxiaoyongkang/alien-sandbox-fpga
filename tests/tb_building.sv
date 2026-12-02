`timescale 1ns/1ps
`include "as_config.vh"
// Actual movement, edits and collision on the real sand-room floor.
module tb_building;
 reg clk=0;always #5 clk=~clk;reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
 wire[14:0] addr;wire we,busy,restart,facing,ground;wire[7:0] data,py,ore;wire[8:0] px;
 wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;wire[1:0] aim,activity;
 wire[31:0] ticks;wire[15:0] cycles;wire[159:0] stats;
 reg[7:0] ram[0:16639];integer n,i,checks=0;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose,stats,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)ram[addr]<=data;end
 task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
 task step;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1600)$fatal(1,"building action budget");end repeat(2)@(negedge clk);end endtask
 initial begin
  $readmemh("assets/world.hex",ram);repeat(4)@(negedge clk);rst=0;send("e");
  @(negedge clk);dut.px=160;dut.py=146;dut.vy=0;dut.gravity_div=1;dut.grounded=1;
  send("5");send("j");step;
  for(i=76;i<=79;i=i+1)if(ram[i*160+84]!=8'he1)$fatal(1,"builder stroke left a floating pillar row=%0d",i);
  if(ram[80*160+84]!=6 || power!=96 || !stats[109])$fatal(1,"pillar not anchored/accounted");checks=checks+1;
  send("w");repeat(4)begin send("d");step;end send("x");repeat(24)step;
  if(px!=166 || py!=138 || !ground)$fatal(1,"cannot jump onto built step x=%0d y=%0d grounded=%b",px,py,ground);checks=checks+1;
  send("1");send("k");send("j");step;repeat(24)step;
  if(py!=146 || !ground || power!=95)$fatal(1,"digging support did not drop player to original floor");checks=checks+1;
  $display("BUILDING_PASS checks=%0d real_seed anchored_pillar jump_on_step mine_support_fall actual_energy",checks);$finish;
 end
 initial begin #20000000;$fatal(1,"building watchdog");end
endmodule
