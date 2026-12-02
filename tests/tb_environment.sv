`timescale 1ns/1ps
`include "as_config.vh"
module tb_environment;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,tick=0,cv=0;reg[7:0] cmd=0;
 wire[14:0] addr;reg[7:0] q;wire we;wire[7:0] data;
 wire busy,restart;wire[8:0] px;wire[7:0] py,ore;wire facing,ground;
 wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;
 wire[1:0] aim,activity;wire[31:0] ticks;wire[15:0] cycles;
 reg[7:0] ram[0:`AS_WORLD_N-1];integer i,n,checks=0;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose, ,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)ram[addr]<=data;end
 task step;begin
  @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;
  while(busy)begin @(negedge clk);n=n+1;if(n>1000)$fatal(1,"environment scan unbounded");end
  repeat(2)@(negedge clk);
 end endtask
 task fixture;begin
  rst=1;repeat(3)@(negedge clk);rst=0;
  for(i=0;i<`AS_WORLD_N;i=i+1)ram[i]=(i/160>=16)?1:0;
  cmd="e";cv=1;@(negedge clk);cv=0;
  dut.vy=0;dut.gravity_div=1;dut.grounded=1;
 end endtask
 initial begin
  repeat(3)@(negedge clk);
  fixture;ram[12*160+19]=5;step;
  if(hp!=92)$fatal(1,"side contact lava damage missing: %0d",hp);checks=checks+1;
  repeat(5)step;if(hp!=92)$fatal(1,"contact damage ignored cooldown");checks=checks+1;
  step;if(hp!=84)$fatal(1,"persistent lava did not damage again");checks=checks+1;
  ram[12*160+19]=1;ram[12*160+18]=5;repeat(8)step;
  if(hp!=84)$fatal(1,"lava damaged through a rock wall");checks=checks+1;
  fixture;ram[9*160+22]=5;step;if(hp!=92)$fatal(1,"head contact lava missed");checks=checks+1;
  fixture;ram[11*160+22]=8'hf7;step;if(hp!=97)$fatal(1,"fire must damage health");checks=checks+1;
  fixture;ram[12*160+19]=5;dut.health=8;step;
  if(hp!=0 || mode!=3)$fatal(1,"lethal lava must end mission");checks=checks+1;
  fixture;ram[15*160+22]=4;dut.ticks=15;step;
  if(o2!=100)$fatal(1,"feet-only water caused drowning");checks=checks+1;
  fixture;ram[9*160+22]=4;dut.ticks=15;step;
  if(o2!=99 || hp!=100)$fatal(1,"submerged head must consume oxygen");checks=checks+1;
  fixture;ram[12*160+19]=8'h45;step;if(hp!=92)$fatal(1,"lava motion state masked contact damage");checks=checks+1;
  $display("ENVIRONMENT_PASS checks=%0d body_contact cooldown fire lava_death head_submersion",checks);$finish;
 end
endmodule
