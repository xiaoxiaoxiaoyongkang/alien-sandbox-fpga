`timescale 1ns/1ps
`include "as_config.vh"
// Terminal transitions must win over coincident commands and cancel all leases.
module tb_game_terminal;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
 wire[14:0] addr;wire we,busy,restart,facing,ground;wire[7:0] data,py,ore;
 wire[8:0] px;wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;
 wire[1:0] aim,activity;wire[31:0] ticks;wire[15:0] cycles;
 reg[7:0] ram[0:`AS_WORLD_N-1];integer i,n,checks=0,writes=0;
 reg[8:0] frozen_x;reg[7:0] frozen_y;reg[31:0] frozen_ticks;integer frozen_writes;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose, ,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)begin ram[addr]<=data;writes=writes+1;end end
 task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
 task step;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1200)$fatal(1,"terminal test timeout");end repeat(2)@(negedge clk);end endtask
 task fresh;begin
  @(negedge clk);rst=1;cv=0;tick=0;repeat(3)@(negedge clk);rst=0;
  for(i=0;i<`AS_WORLD_N;i=i+1)ram[i]=(i/160>=16)?1:0;
  send("e");dut.vy=0;dut.gravity_div=1;dut.grounded=1;
 end endtask
 task hold_terminal(input[2:0] expected);begin
  frozen_x=px;frozen_y=py;frozen_ticks=ticks;frozen_writes=writes;
  for(i=0;i<40;i=i+1)begin
   send("a");send("d");send("w");send("j");send("1");send("2");send("3");send("4");send("5");send("6");send("i");send("k");send("f");send("e");send("p");step;
   if(mode!=expected || px!=frozen_x || py!=frozen_y || ticks!=frozen_ticks || writes!=frozen_writes || busy || activity!=0)
    $fatal(1,"terminal state accepted action mode=%0d xy=%0d,%0d busy=%0d activity=%0d",mode,px,py,busy,activity);
  end
  if(tool!=0 || aim!=0)$fatal(1,"terminal accepted tool/aim commands");
  checks=checks+1;
 end endtask
 initial begin
  fresh;
  // User-visible failure + movement: a coincident pause used to overwrite LOSE.
  ram[12*160+19]=5;dut.health=8;
  @(negedge clk);tick=1;@(negedge clk);tick=0;
  while(!(dut.state==9 && dut.contact_col==6 && dut.contact_row==7))@(negedge clk);
  cmd="p";cv=1;@(negedge clk);cv=0;repeat(2)@(negedge clk);
  if(mode!=4 || hp!=8)$fatal(1,"pause must precede lethal lava mode=%0d hp=%0d",mode,hp);
  send("p");step;if(mode!=3 || hp!=0)$fatal(1,"lava must kill after resume");
  hold_terminal(3);
  send("r");if(mode!=0 || px!=40 || py!=18 || hp!=100)$fatal(1,"R failed to reset terminal");
  send("e");step;if(mode!=1 || px!=40)$fatal(1,"stale terminal movement replayed on restart");checks=checks+1;
  fresh;dut.oxygen=1;dut.second_div=29;send("d");frozen_x=px;frozen_y=py;
  @(negedge clk);tick=1;cmd="p";cv=1;@(negedge clk);tick=0;cv=0;repeat(3)@(negedge clk);
  if(mode!=4 || o2!=1 || px!=frozen_x || py!=frozen_y || busy)$fatal(1,"pause must precede oxygen deadline");
  send("p");step;if(mode!=3 || o2!=0)$fatal(1,"oxygen loss after resume");
  hold_terminal(3);
  fresh;ram[12*160+19]=8'hf7;dut.health=3;step;
  if(mode!=3 || hp!=0)$fatal(1,"lethal fire");hold_terminal(3);
  fresh;ram[9*160+22]=4;dut.oxygen=1;dut.ticks=15;step;
  if(mode!=3 || o2!=0)$fatal(1,"lethal submersion");hold_terminal(3);
  fresh;dut.px=260;dut.py=180;dut.banked_fuel=8;send("e");step;if(mode!=2)$fatal(1,"win fixture");hold_terminal(2);
  // Pause during a movement or write phase must stop that very operation.
  fresh;send("d");@(negedge clk);tick=1;@(negedge clk);tick=0;
  while(dut.state!=2)@(negedge clk);
  frozen_x=px;frozen_y=py;cmd="p";cv=1;@(negedge clk);cv=0;
  if(mode!=4 || busy || px!=frozen_x || py!=frozen_y)$fatal(1,"pause did not cancel in-flight movement");
  repeat(3)step;send("a");send("j");send("w");send("p");step;
  if(mode!=1 || px!=frozen_x || activity!=0)$fatal(1,"pause replayed stale input");checks=checks+1;
  fresh;ram[9*160+24]=2;send("j");@(negedge clk);tick=1;@(negedge clk);tick=0;
  while(dut.state!=7)@(negedge clk);
  frozen_writes=writes;cmd="p";cv=1;@(negedge clk);cv=0;
  if(mode!=4 || busy || writes!=frozen_writes || ore!=0 || power!=100 || ram[9*160+24]!=2)
   $fatal(1,"canceled terrain write changed RAM or resource accounting");checks=checks+1;
  $display("GAME_TERMINAL_PASS checks=%0d loss_pause_race oxygen_abort terminal_freeze restart_no_stale_leases pause_inflight",checks);$finish;
 end
 initial begin #20000000;$fatal(1,"terminal fixture watchdog");end
endmodule
