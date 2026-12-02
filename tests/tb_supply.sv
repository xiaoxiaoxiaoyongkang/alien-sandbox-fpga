`timescale 1ns/1ps
`include "as_config.vh"
// Authentic A/B seed cells with controlled positions/resources. This isolates
// station interaction; normal-input complete missions remain a separate gate.
module tb_supply;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
 wire[14:0] addr;wire we,busy,restart,facing,ground;
 wire[7:0] data,py,ore;wire[8:0] px;
 wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;
 wire[1:0] aim,activity;wire[31:0] ticks;wire[15:0] cycles;wire[159:0] stats;
 reg[7:0] ram[0:16639];integer i,n,v,checks=0,fd,mf,j;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose,stats,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)ram[addr]<=data;end
 task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
 task step;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1600)$fatal(1,"supply action budget");end repeat(2)@(negedge clk);end endtask
 task fresh;begin
  @(negedge clk);rst=1;repeat(3)@(negedge clk);rst=0;
  if(v)begin $readmemh("assets/level2.hex",ram);send("l");end
  else $readmemh("assets/world.hex",ram);
  send("e");
 end endtask
 task place(input integer xx,yy);begin
  @(negedge clk);dut.px=xx;dut.py=yy;dut.vy=0;dut.gravity_div=1;dut.grounded=1;
  dut.left_time=0;dut.right_time=0;dut.use_time=0;dut.jump_pending=0;
 end endtask
 task save(input string name);begin
  mf=$fopen($sformatf("build/reports/%s_world.hex",name),"w");
  for(j=0;j<16640;j=j+1)$fwrite(mf,"%02x\n",ram[j]);$fclose(mf);
  fd=$fopen($sformatf("build/reports/%s_state.json",name),"w");
  $fwrite(fd,"{\"px\":%0d,\"py\":%0d,\"facing\":%0d,\"mode\":%0d,\"aim\":%0d,\"ticks\":%0d,\"notice\":%0d,\"health\":%0d,\"hurt\":0,\"oxygen\":%0d,\"energy\":%0d,\"ore\":%0d,\"fuel\":%0d,\"tool\":%0d,\"pose\":%0d,\"ready\":1,\"controlled_fixture\":true,\"run_stats\":%0d}\n",px,py,facing,mode,aim,ticks,notice,hp,o2,power,ore,fuel,tool,pose,stats);$fclose(fd);
 end endtask
 task depleted;begin dut.oxygen=40;dut.energy=92;dut.health=91;dut.ore=16;dut.fuel=4;end endtask
 initial begin
  for(v=0;v<2;v=v+1)begin
   fresh;place(260,186);depleted;send("e");step;
   if(fuel!=4 || stats[7:4]!=0 || o2!=40 || power!=92 || hp!=91 || stats[57:54]!=9)
    $fatal(1,"ship must reject deposit and direct cargo to actual supply point");
   if(v)save("fixture_ship_cargo");checks=checks+1;
   place(40,26);send("e");step;
   if(fuel!=0 || stats[7:4]!=4 || o2!=100 || power!=100 || hp!=100)$fatal(1,"base deposit/refill not atomic");
   if(v)save("fixture_refilled");checks=checks+1;
   // Reproduce the old immediate 99% after an otherwise successful deposit.
   fresh;place(40,26);depleted;dut.second_div=28;send("e");step;
   if(dut.second_div!=29 || o2!=100)$fatal(1,"refill changed mission-clock phase");
   repeat(30)step;
   if(o2!=100 || stats[28:16]!=1)$fatal(1,"first-second refill visibility or elapsed time lost");checks=checks+1;
   // Both edges of the real immutable base pad, with the centre outside it.
   fresh;place(9,26);depleted;send("e");step;
   if(fuel!=0 || stats[7:4]!=4 || o2!=100)$fatal(1,"left foot edge missed base pad");checks=checks+1;
   fresh;place(65,26);depleted;send("e");step;
   if(fuel!=0 || stats[7:4]!=4 || o2!=100)$fatal(1,"right foot edge missed base pad");checks=checks+1;
   fresh;place(40,18);depleted;send("e");step;
   if(fuel!=4 || stats[7:4]!=0 || o2!=40 || stats[57:54]!=12)$fatal(1,"airborne refill accepted or silent rejection");checks=checks+1;
   fresh;place(156,92);depleted;dut.banked_fuel=1;send("e");step;
   if(fuel!=4 || stats[7:4]!=1 || o2!=40 || stats[57:54]!=10)$fatal(1,"locked camp gave supplies");checks=checks+1;
   dut.banked_fuel=4;dut.fuel=2;send("e");step;
   if(fuel!=0 || stats[7:4]!=6 || o2!=100 || power!=100 || hp!=100 || !stats[53])$fatal(1,"camp transfer/refill failed");checks=checks+1;
   place(171,92);dut.oxygen=21;dut.energy=19;dut.health=17;send("e");step;
   if(o2!=100 || power!=100 || hp!=100 || stats[57:54]!=6)$fatal(1,"camp edge/empty cargo refill failed");checks=checks+1;
   // Repeated resupply may restore oxygen but never restarts evacuation time.
   place(156,92);dut.evac_active=1;dut.evac_seconds=20;dut.second_div=0;
   for(i=0;i<60;i=i+1)begin send("e");step;end
   if(stats[71:65]!=18 || o2!=100 || stats[28:16]!=2)$fatal(1,"refill postponed evacuation or lost mission seconds");checks=checks+1;
   send("p");repeat(35)step;if(stats[71:65]!=18 || mode!=4)$fatal(1,"pause changed supply timer");checks=checks+1;
  end
  $display("SUPPLY_PASS checks=%0d both_actual_seeds ship_cargo_rejected base_atomic_full camp_edges airborne_locked first_second_full evacuation_not_extended",checks);$finish;
 end
 initial begin #30000000;$fatal(1,"supply watchdog");end
endmodule
