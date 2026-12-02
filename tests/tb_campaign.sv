`timescale 1ns/1ps
`include "as_config.vh"
module tb_campaign;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;wire[14:0] addr;wire we,busy,restart,facing,ground;
 wire[7:0] data,py,ore;wire[8:0] px;wire[6:0] o2,power,hp,notice;wire[3:0] fuel;
 wire[2:0] tool,mode,pose;wire[1:0] aim,activity;wire[31:0] ticks;wire[63:0] stats;wire[15:0] cycles;
 reg[7:0] ram[0:`AS_WORLD_N-1];integer i,n,checks=0;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose,stats,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)ram[addr]<=data;end
 task send(input[7:0] c);begin @(negedge clk);cv=1;cmd=c;@(negedge clk);cv=0;end endtask
 task step;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1200)$fatal(1,"campaign timeout");end repeat(2)@(negedge clk);end endtask
 initial begin
  for(i=0;i<`AS_WORLD_N;i=i+1)ram[i]=(i/160>=16)?6:0;
  repeat(4)@(negedge clk);rst=0;send("e");
  // Single R in PLAY/PAUSE arms confirmation; a delayed second press expires.
  send("r");if(mode!=1 || restart || !stats[0])$fatal(1,"single R erased play");checks=checks+1;
  repeat(16)step;send("r");if(mode!=1 || restart)$fatal(1,"expired R window accepted");
  send("r");if(mode!=0 || !restart)$fatal(1,"double R did not restart");checks=checks+1;
  send("e");send("p");send("r");if(mode!=4)$fatal(1,"single R erased pause");send("r");if(mode!=0)$fatal(1,"double R pause");checks=checks+1;
  send("e");@(negedge clk);dut.px=40;dut.py=18;dut.vy=0;dut.gravity_div=1;dut.fuel=3;dut.elapsed_seconds=12;
  send("e");step;if(stats[7:4]!=3 || fuel!=0)$fatal(1,"base failed to transfer fuel");checks=checks+1;
  @(negedge clk);dut.fuel=2;dut.health=8;dut.damage_cooldown=0;ram[12*160+19]=5;step;
  if(mode!=3 || stats[31:29]!=1 || stats[15:8]!=1)$fatal(1,"lava death statistics");
  if(stats[52:49]!=2 || stats[63:61]!=2 || fuel!=0)$fatal(1,"death did not create rescue cargo");
  send("r");if(mode!=0 || restart || fuel!=0 || stats[7:4]!=3 || stats[15:8]!=1 || stats[28:16]!=12 || stats[52:49]!=2)$fatal(1,"retry lost stored progress, world or rescue");checks=checks+1;
  send("r");send("r");if(restart || stats[7:4]!=3 || stats[52:49]!=2 || stats[0])$fatal(1,"extra R on title erased or armed saved mission");
  send("n");if(mode!=0 || stats[7:4]!=3)$fatal(1,"single N erased campaign");send("n");if(fuel!=0 || stats[63:4]!=0 || !restart)$fatal(1,"new campaign not clean");checks=checks+1;
  send("e");@(negedge clk);dut.second_div=29;step;if(stats[28:16]!=1)$fatal(1,"elapsed seconds");send("p");repeat(32)step;if(stats[28:16]!=1)$fatal(1,"pause counted elapsed game time");checks=checks+1;
  send("r");send("r");send("e");@(negedge clk);dut.health=3;dut.damage_cooldown=0;ram[12*160+19]=8'hf7;step;if(stats[31:29]!=2)$fatal(1,"fire cause");checks=checks+1;
  send("r");send("e");@(negedge clk);dut.oxygen=1;dut.second_div=29;step;if(stats[31:29]!=3)$fatal(1,"oxygen cause");checks=checks+1;
  $display("CAMPAIGN_PASS checks=%0d confirm_restart banked_fuel retained_deaths elapsed_time death_causes",checks);$finish;
 end
 initial begin #20000000;$fatal(1,"campaign watchdog");end
endmodule
