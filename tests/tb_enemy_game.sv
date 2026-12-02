`timescale 1ns/1ps
// Event boundary contract, complementing real RAM AI and normal-input missions.
module tb_enemy_game;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,tick=0,cv=0,hit=0,charge=0,spawn=0,kill=0;reg[7:0] cmd=0,q=0;
 reg[2:0] kills=0;reg[1:0] alive=0;
 wire[14:0] addr;wire we,busy,restart,face,ground;wire[7:0] data,py,ore;wire[8:0] px;
 wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;wire[1:0] aim,activity;
 wire[31:0] ticks,shot;wire[15:0] cycles;wire[159:0] stats;integer checks=0;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,face,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose,stats,kills,alive,hit,charge,spawn,kill,shot);
 task key(input[7:0] k);begin @(negedge clk);cv=1;cmd=k;@(negedge clk);cv=0;end endtask
 task pulse;begin @(negedge clk);hit=1;@(negedge clk);hit=0;end endtask
 initial begin
  repeat(3)@(negedge clk);rst=0;key("e");pulse;if(hp!=100)$fatal(1,"base not safe");checks=checks+1;
  @(negedge clk);dut.px=220;dut.py=120;pulse;
  if(hp!=95)$fatal(1,"enemy contact health");pulse;if(hp!=95)$fatal(1,"enemy cooldown");checks=checks+1;
  @(negedge clk);charge=1;@(negedge clk);charge=0;
  if(power!=99 || !stats[105])$fatal(1,"enemy-only drill payment");checks=checks+1;
  kills=2;alive=1;#1;if(stats[153:151]!=2 || stats[155:154]!=1 || stats[104:89]!=1100)$fatal(1,"kill score/ABI");checks=checks+1;
  @(negedge clk);dut.damage_cooldown=0;dut.health=5;hit=1;cv=1;cmd="p";
  @(negedge clk);cv=0;hit=0;
  if(mode!=4 || hp!=5)$fatal(1,"pause lost damage race");checks=checks+1;
  charge=1;pulse;charge=0;if(hp!=5 || power!=99)$fatal(1,"paused event effects");checks=checks+1;
  key("p");pulse;if(mode!=3 || hp!=0 || stats[31:29]!=6)$fatal(1,"crawler death cause");checks=checks+1;
  charge=1;pulse;charge=0;if(power!=99)$fatal(1,"terminal event payment");checks=checks+1;
  key("r");if(mode!=0 || hp!=100)$fatal(1,"retry failed");checks=checks+1;
  key("e");@(negedge clk);dut.px=156;dut.py=92;dut.relay_active=1;pulse;
  if(hp!=100)$fatal(1,"camp not safe");checks=checks+1;
  $display("ENEMY_GAME_PASS checks=%0d contact cooldown paid_drill score ABI pause lethal freeze retry safety",checks);$finish;
 end
endmodule
