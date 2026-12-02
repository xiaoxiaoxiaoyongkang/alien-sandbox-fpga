`timescale 1ns/1ps
`include "as_config.vh"
// Resource/state transitions use real as_game. Placement and initial cargo are
// explicit fixtures; real seed is used for the two renderer evidence states.
module tb_expedition;
 reg clk=0;always #5 clk=~clk;reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
 wire[14:0] addr;wire we,busy,restart,facing,ground;wire[7:0] data,py,ore;wire[8:0] px;
 wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;wire[1:0] aim,activity;
 wire[31:0] ticks;wire[159:0] stats;wire[15:0] cycles;
 reg[7:0] ram[0:`AS_WORLD_N-1];integer i,n,checks=0,writes=0,before_writes,fd,mf;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose,stats,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)begin
  if(addr>=`AS_WORLD_N || ram[addr][3:0]==6)$fatal(1,"mission edited immutable/OOB cell");
  ram[addr]<=data;writes=writes+1;
 end end
 task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
 task step;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;
  while(busy)begin @(negedge clk);n=n+1;if(n>1200)$fatal(1,"expedition stuck");end repeat(2)@(negedge clk);
 end endtask
 task fresh;begin
  @(negedge clk);rst=1;cv=0;tick=0;repeat(3)@(negedge clk);rst=0;
  $readmemh("assets/world.hex",ram);send("e");
 end endtask
 task base(input[3:0] cargo);begin
  @(negedge clk);dut.px=40;dut.py=26;dut.vy=0;dut.gravity_div=1;dut.fuel=cargo;
  dut.use_time=0;dut.interact_pending=0;send("e");step;
 end endtask
 task save(input string name);begin
  mf=$fopen({"build/reports/",name,"_world.hex"},"w");fd=$fopen({"build/reports/",name,"_state.json"},"w");
  for(i=0;i<`AS_WORLD_N;i=i+1)$fwrite(mf,"%02x\n",ram[i]);$fclose(mf);
  $fwrite(fd,"{\"px\":%0d,\"py\":%0d,\"facing\":%0d,\"mode\":%0d,\"aim\":%0d,\"ticks\":%0d,\"notice\":%0d,\"health\":%0d,\"hurt\":0,\"oxygen\":%0d,\"energy\":%0d,\"ore\":%0d,\"fuel\":%0d,\"tool\":%0d,\"pose\":%0d,\"ready\":1,\"controlled_fixture\":true,\"run_stats\":%0d}\n",px,py,facing,mode,aim,ticks,notice,hp,o2,power,ore,fuel,tool,pose,stats);$fclose(fd);
 end endtask
 initial begin
  fresh;send("6");if(tool!=0 || stats[57:54]!=8)$fatal(1,"lava tool bypassed bank lock");checks=checks+1;
  base(2);if(stats[7:4]!=2 || fuel!=0 || stats[60:58]!=2 || stats[57:54]!=3)$fatal(1,"deposit did not transfer/unlock relay");checks=checks+1;
  @(negedge clk);dut.px=156;dut.py=92;dut.vy=0;dut.gravity_div=1;send("e");step;
  if(!stats[53] || hp!=100 || o2!=100)$fatal(1,"relay failed to activate on real support");checks=checks+1;
  base(2);if(stats[7:4]!=4 || fuel!=0 || stats[57:54]!=4)$fatal(1,"lava upgrade not visible");send("6");if(tool!=5)$fatal(1,"unlocked lava inaccessible");checks=checks+1;
  // At an empty patch, multiple actual writes still charge exactly one stroke.
  @(negedge clk);dut.px=36;dut.py=4;dut.vy=0;dut.gravity_div=1;dut.energy=100;dut.use_time=0;
  before_writes=writes;send("j");step;if(writes<=before_writes || power!=92)$fatal(1,"lava energy not atomic");checks=checks+1;
  @(negedge clk);dut.px=80;dut.py=4;dut.vy=0;dut.gravity_div=1;dut.energy=7;dut.use_time=0;
  before_writes=writes;send("j");step;if(writes!=before_writes || power!=7)$fatal(1,"lava underflow at low power");checks=checks+1;
  // A confirmed world write is canceled by P without spending eight energy.
  @(negedge clk);dut.energy=100;dut.use_time=0;dut.py=4;dut.vy=0;dut.gravity_div=1;
  send("j");@(negedge clk);tick=1;@(negedge clk);tick=0;
  n=0;while(dut.state!=7)begin @(negedge clk);n=n+1;if(n>1200)$fatal(1,"no lava AW");end
  before_writes=writes;cmd="p";cv=1;@(negedge clk);cv=0;
  if(mode!=4 || power!=100 || writes!=before_writes)$fatal(1,"paused lava write charged");send("p");checks=checks+1;
  // Activate relay with actual E, then move aside to show its beacon.
  @(negedge clk);dut.px=156;dut.py=92;dut.vy=0;dut.gravity_div=1;dut.use_time=0;
  send("1");send("e");step;repeat(5)begin send("a");step;end send("x");save("fixture_relay");
  // Real seed lava causes death and creates cargo, with world edits retained.
  @(negedge clk);dut.px=156;dut.py=192;dut.vy=0;dut.gravity_div=1;dut.health=8;
  dut.damage_cooldown=0;dut.fuel=3;dut.use_time=0;step;
  if(mode!=3 || stats[63:61]!=3 || stats[52:49]!=3 || fuel!=0 || stats[7:4]!=4)$fatal(1,"death did not protect bank/drop cargo");checks=checks+1;
  ram[5*160+120]=1;send("r");if(restart || px!=156 || py!=92 || !stats[53] || ram[5*160+120]!=1)$fatal(1,"retry reset world/relay");send("e");save("fixture_recovery");checks=checks+1;
  // Capacity-limited touch recovery takes only available room, then empties.
  @(negedge clk);dut.px=156;dut.py=92;dut.vy=0;dut.gravity_div=1;
  dut.drop_x=156;dut.drop_y=92;dut.drop_amount=5;dut.fuel=3;step;
  if(fuel!=4 || stats[52:49]!=4 || stats[57:54]!=7)$fatal(1,"rescue overflowed capacity or lost quantity");checks=checks+1;
  base(4);if(stats[7:4]!=8 || fuel!=0 || stats[52:49]!=4)$fatal(1,"second sortie did not finish bank target");checks=checks+1;
  @(negedge clk);dut.px=260;dut.py=180;dut.vy=0;dut.use_time=0;send("e");step;
  if(mode!=2)$fatal(1,"stored fuel did not enable extraction");send("r");
  if(!restart || stats[63:0]!=0 || stats[110:105]!=0 || fuel!=0 || ore!=0)$fatal(1,"victory restart retained mission state");checks=checks+1;
  $display("EXPEDITION_PASS checks=%0d transfer_conserved relay_spawn lava_unlock atomic_energy rescue_capacity world_preserved stored_victory",checks);$finish;
 end
 initial begin #30000000;$fatal(1,"expedition watchdog");end
endmodule
