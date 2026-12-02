`timescale 1ns/1ps
`include "as_config.vh"
module tb_rescue;
 reg clk=0;always #5 clk=~clk;reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
 wire[14:0] addr;wire we,busy,restart,facing,ground;wire[7:0] data,py,ore;wire[8:0] px;
 wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;wire[1:0] aim,activity;
 wire[31:0] ticks;wire[15:0] cycles;wire[159:0] stats;
 reg[7:0] ram[0:16639];integer n,checks=0;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose,stats,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)ram[addr]<=data;end
 task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
 task step;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1600)$fatal(1,"rescue safety scan budget");end repeat(2)@(negedge clk);end endtask
 task fresh;begin @(negedge clk);rst=1;repeat(3)@(negedge clk);rst=0;$readmemh("assets/world.hex",ram);send("e");end endtask
 task place(input integer xx,yy);begin @(negedge clk);dut.px=xx;dut.py=yy;dut.vy=0;dut.gravity_div=1;dut.left_time=0;dut.right_time=0;dut.use_time=0;end endtask
 task foothold;begin place(248,124);repeat(2)step;if(dut.safe_x!=248 || dut.safe_y!=124)$fatal(1,"did not record actual safe foothold");end endtask
 task die;begin place(156,192);dut.fuel=3;dut.health=8;dut.damage_cooldown=0;step;if(mode!=3 || stats[52:49]!=3)$fatal(1,"death did not finish bounded salvage scan");end endtask
 initial begin
  fresh;foothold;die;
  if(stats[40:32]!=248 || stats[48:41]!=124 || stats[150])$fatal(1,"safe salvage was teleported to spawn");checks=checks+1;
  send("r");send("e");repeat(2)step;
  if(fuel!=0 || stats[52:49]!=3)$fatal(1,"suicide transported cargo to respawn");
  place(248,124);step;if(fuel!=3 || stats[52:49]!=0)$fatal(1,"returning to safe ledge did not recover cargo");checks=checks+1;
  fresh;foothold;ram[63*160+125]=5;die;
  if(stats[40:32]!=40 || stats[48:41]!=26 || stats[150])$fatal(1,"flooded foothold was not replaced by safe base");checks=checks+1;
  fresh;foothold;dut.relay_active=1;ram[63*160+125]=5;ram[47*160+79]=5;ram[13*160+20]=5;die;
  if(!stats[150] || stats[52:49]!=3)$fatal(1,"all unsafe candidates did not use protected locker");
  send("r");send("e");ram[13*160+20]=0;place(40,26);
  dut.banked_fuel=6;dut.fuel=2;send("e");step;
  if(stats[7:4]!=6 || stats[64] || fuel!=4 || stats[52:49]!=1)$fatal(1,"locker recovery speculatively triggered deposit/evacuation");
  dut.banked_fuel=0;dut.fuel=0;dut.drop_amount=3;dut.rescue_locker=1;send("e");step;
  if(fuel!=3 || stats[52:49]!=0 || stats[150] || stats[7:4]!=0)$fatal(1,"base locker recovery not conserved");
  send("e");step;if(stats[7:4]!=3 || fuel!=0)$fatal(1,"recovered locker cargo did not transfer");checks=checks+1;
  fresh;dut.banked_fuel=8;dut.evac_active=1;dut.evac_seconds=1;dut.second_div=29;dut.elapsed_seconds=89;step;
  if(mode!=3 || stats[71:65]!=0 || stats[28:16]!=90 || stats[31:29]!=5)$fatal(1,"final evacuation second off by one");checks=checks+1;
  fresh;place(78,50);send("j");step;send("5");send("i");step;
  if(stats[148:146]!=0 || stats[145:144]!=0 || !stats[134])$fatal(1,"feedback metadata followed uncommitted tool/aim");checks=checks+1;
  $display("RESCUE_PASS checks=%0d last_safe_scanned no_suicide_transport hazard_fallback protected_locker terminal_zero committed_feedback",checks);$finish;
 end
 initial begin #20000000;$fatal(1,"rescue watchdog");end
endmodule
