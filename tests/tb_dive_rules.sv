`timescale 1ns/1ps
`include "as_config.vh"
`include "as_level_layout.vh"
module tb_dive_rules;
 reg clk=0;always #5 clk=~clk;reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
 wire[14:0] addr;wire we,busy,restart,facing,ground;wire[7:0] data,py,ore;
 wire[8:0] px;wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;
 wire[1:0] aim,activity;wire[31:0] ticks;wire[15:0] cycles;wire[159:0] stats;
 reg[7:0] ram[0:`AS_WORLD_N-1];integer i,n,k,v,origin,empty_apex,loaded_apex,lowest,checks=0,writes=0,before_writes,starter,total,fd,mf,before_power;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose,stats,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)begin
  if(addr>=`AS_WORLD_N || ram[addr][3:0]==6)$fatal(1,"dive immutable/OOB edit");ram[addr]<=data;writes=writes+1;
 end end
 task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
 task step;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1600)$fatal(1,"dive action budget");end repeat(2)@(negedge clk);end endtask
 task fresh;begin @(negedge clk);rst=1;repeat(3)@(negedge clk);rst=0;send("e");$readmemh("assets/world.hex",ram);end endtask
 task place(input integer xx,yy);begin @(negedge clk);dut.px=xx;dut.py=yy;dut.vy=0;dut.gravity_div=1;dut.left_time=0;dut.right_time=0;dut.use_time=0;end endtask
 task deposit;begin place(40,26);dut.fuel=4;send("e");step;end endtask
 task save(input string name);begin
  mf=$fopen({"build/reports/",name,"_world.hex"},"w");fd=$fopen({"build/reports/",name,"_state.json"},"w");
  for(i=0;i<`AS_WORLD_N;i=i+1)$fwrite(mf,"%02x\n",ram[i]);$fclose(mf);
  $fwrite(fd,"{\"px\":%0d,\"py\":%0d,\"facing\":%0d,\"mode\":%0d,\"aim\":%0d,\"ticks\":%0d,\"notice\":%0d,\"health\":%0d,\"hurt\":0,\"oxygen\":%0d,\"energy\":%0d,\"ore\":%0d,\"fuel\":%0d,\"tool\":%0d,\"pose\":%0d,\"ready\":1,\"controlled_fixture\":true,\"run_stats\":%0d}\n",px,py,facing,mode,aim,ticks,notice,hp,o2,power,ore,fuel,tool,pose,stats);$fclose(fd);
 end endtask
 initial begin
  for(v=0;v<2;v=v+1)begin
   fresh;if(v)begin $readmemh("assets/level2.hex",ram);dut.level_select=1;end
   total=0;starter=0;for(i=0;i<`AS_WORLD_N;i=i+1)if(ram[i]==2)begin total=total+1;if(i/160<40)starter=starter+1;end
   if(starter!=16 || total!=32)$fatal(1,"starter bypasses second dive %0d/%0d",starter,total);checks=checks+1;
   // Real four-cell fuel wall rejects drill, ignites only on actual fire write.
   place(v?192:238,v?140:146);send(v?"k":"i");before_writes=writes;send("j");step;
   if(ram[(v?77:72)*160+(v?98:120)]!=9)$fatal(1,"drill erased bonded fuel");
   send("4");send("j");step;if(ram[(v?77:72)*160+(v?98:120)][3:0]!=7 || !stats[108])$fatal(1,"fire key did not ignite cell=%h mask=%b xy=%0d,%0d hp=%0d tool=%0d",ram[(v?77:72)*160+(v?98:120)],stats[110:105],px,py,hp,tool);checks=checks+1;
   // No water: repeated jump under the low roof must not permit hovering.
   place(v?90:259,124);dut.grounded=1;
   repeat(110)begin send("w");send(v?"a":"d");step;end
   if(mode!=3)$fatal(1,"water gate bypassed by ceiling jump x=%0d y=%0d hp=%0d",px,py,hp);
   @(negedge clk);dut.mode=1;dut.health=100;dut.oxygen=100;dut.damage_cooldown=0;
   // Traverse the real low-roof trench by laying overlapping water strokes.
   place(v?82:259,124);send("3");send("k");before_power=power;
   for(k=0;k<12;k=k+1)begin send("j");step;send(v?"a":"d");step;send("x");end
   if(ram[69*160+(v?43:132)][3:0]!=1 || (v?(px>55):(px<284)) || hp==0 || !stats[107] || (before_power-power)%8!=0)$fatal(1,"water bridge route/power failed x=%0d hp=%0d pwr=%0d",px,hp,power);checks=checks+1;
   send("1");send("f");for(k=0;k<12;k=k+1)begin send(v?"a":"d");send("j");step;end send("x");
   if(ore!=8 || fuel!=2 || hp==0)$fatal(1,"water crossing passed but far seam is not mineable ore=%0d fuel=%0d",ore,fuel);
   if(v)save("fixture_variant");
  end
  fresh;place(78,50);send("j");step;
  if(!stats[134] || stats[118:116]!=3)$fatal(1,"dig feedback missing committed hit");save("fixture_dig");
  // A single event is one 3x4 stroke, never a multi-frame lease.
  fresh;for(i=0;i<`AS_WORLD_N;i=i+1)ram[i]=(i/160>=70)?1:0;
  place(40,126);send("j");step;before_writes=writes;repeat(6)step;
  if(writes!=before_writes || dut.use_time!=0)$fatal(1,"J repeated after one stroke");checks=checks+1;
  // Cargo speeds 6 / average 5 / 4 native pixels, same jump apex.
  for(v=0;v<3;v=v+1)begin
   place(40,126);dut.fuel=(v==0)?0:(v==1)?2:4;dut.ticks=0;origin=px;
   repeat(10)begin send("d");step;end send("x");
   if((px-origin)*2!=((v==0)?60:(v==1)?50:40))$fatal(1,"cargo speed variant=%0d delta=%0d",v,(px-origin)*2);checks=checks+1;
  end
  for(v=0;v<2;v=v+1)begin
   place(40,126);dut.fuel=v?4:0;dut.grounded=1;lowest=py;send("w");repeat(24)begin step;if(py<lowest)lowest=py;end
   if(v==0)empty_apex=126-lowest;else loaded_apex=126-lowest;
  end
  if(empty_apex!=20 || loaded_apex!=empty_apex)$fatal(1,"cargo changed jump");checks=checks+1;
  fresh;deposit;deposit;if(stats[7:4]!=8 || !stats[64] || stats[71:65]!=90 || mode!=1)$fatal(1,"bank 8 did not start evacuation");checks=checks+1;
  place(240,180);dut.ticks=8;save("fixture_evac");place(40,26);
  send("p");repeat(100)step;if(stats[71:65]!=90 || o2!=100)$fatal(1,"pause advanced evacuation");send("p");
  // Isolate normal evacuation oxygen cost after the separately tested
  // one-second refill grace (tb_supply covers its boundary and clock safety).
  dut.refill_oxygen_grace=0;dut.second_div=29;step;if(stats[71:65]!=89 || o2!=98)$fatal(1,"evacuation oxygen/countdown");
  dut.evac_seconds=30;#1;if(stats[142:136]!=99)$fatal(1,"60-second pressure line at ship deck");
  dut.evac_seconds=1;dut.oxygen=100;dut.second_div=29;step;
  if(mode!=3 || stats[31:29]!=5 || stats[71:65]!=0)$fatal(1,"evacuation timeout not terminal/zero");send("r");
  if(restart || stats[71:65]!=90 || stats[7:4]!=8)$fatal(1,"evac retry reset mission");checks=checks+1;
  fresh;dut.relay_active=1;place(156,92);repeat(2)step;dut.fuel=3;place(156,192);dut.health=0;step;
  if(mode!=3 || stats[40:32]!=156 || stats[48:41]!=92 || stats[52:49]!=3)$fatal(1,"salvage remained in lethal lava");checks=checks+1;
  fresh;dut.banked_fuel=8;dut.elapsed_seconds=400;dut.ore=32;dut.tools_used=63;
  place(260,180);send("e");step;
  if(mode!=2 || stats[113:111]!=7 || stats[115:114]!=2 || stats[104:89]!=1464 || stats[88:73]!=1464)$fatal(1,"rank/best/badges score");
  save("fixture_badges");send("r");if(stats[88:73]!=1464 || stats[110:105]!=0)$fatal(1,"best score did not survive new mission");
  send("l");if(!stats[72] || stats[88:73]!=0 || !restart)$fatal(1,"title layout selection");checks=checks+1;
  $display("DIVE_RULES_PASS checks=%0d both_real_seeds water_bridge fire_key single_stroke cargo_speed jump_same evac_pause_timeout safe_salvage best_rank_badges",checks);$finish;
 end
 initial begin #150000000;$fatal(1,"dive rules watchdog");end
endmodule
