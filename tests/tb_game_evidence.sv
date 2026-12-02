`timescale 1ns/1ps
`include "as_config.vh"
// Controlled position/resource setup. Game transitions and mining use real RTL.
// This is explicitly not a human playthrough of the level.
module tb_game_evidence;
 reg clk=0;always #5 clk=~clk;reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
 wire[14:0] addr;wire we,busy,restart,facing,ground;wire[7:0] data,py,ore;
 wire[8:0] px;wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;wire[1:0] aim,activity;
 wire[159:0] stats;wire[31:0] ticks;wire[15:0] cycles;reg[7:0] ram[0:`AS_WORLD_N-1];integer i,n,fd,mf,writes=0;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose, stats,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)begin ram[addr]<=data;writes=writes+1;end end
 task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
 task advance;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1200)$fatal(1,"game evidence timeout");end repeat(2)@(negedge clk);end endtask
 task save(input string name);begin
  mf=$fopen({"build/reports/",name,"_world.hex"},"w");fd=$fopen({"build/reports/",name,"_state.json"},"w");
  for(i=0;i<`AS_WORLD_N;i=i+1)$fwrite(mf,"%02x\n",ram[i]);$fclose(mf);
  $fwrite(fd,"{\"px\":%0d,\"py\":%0d,\"facing\":%0d,\"mode\":%0d,\"aim\":%0d,\"ticks\":%0d,\"notice\":%0d,\"health\":%0d,\"hurt\":0,\"oxygen\":%0d,\"energy\":%0d,\"ore\":%0d,\"fuel\":%0d,\"tool\":%0d,\"pose\":%0d,\"ready\":1,\"controlled_fixture\":true,\"run_stats\":%0d}\n",px,py,facing,mode,aim,ticks,notice,hp,o2,power,ore,fuel,tool,pose,stats);$fclose(fd);
 end endtask
 initial begin
  $readmemh("assets/world.hex",ram);repeat(4)@(negedge clk);rst=0;send(13);
  @(negedge clk);dut.px=78;dut.py=50;dut.vy=0;dut.grounded=1;
  send("j");advance;repeat(2)begin send("j");advance;end if(ore==0 || power>=100 || writes==0)$fatal(1,"visual mining did not edit/collect real ore");save("fixture_mined");
  send("p");if(mode!=4)$fatal(1,"pause fixture transition");save("fixture_paused");send("p");
  @(negedge clk);dut.px=156;dut.py=192;dut.vy=0;dut.use_time=0;dut.health=100;dut.damage_cooldown=0;
  advance;if(hp!=92)$fatal(1,"visual hurt did not contact real lava hp=%0d",hp);save("fixture_hurt");
  @(negedge clk);dut.health=8;dut.damage_cooldown=0;advance;if(mode!=3 || hp!=0)$fatal(1,"visual failure transition");save("fixture_failed");
  send("r");send(13);@(negedge clk);dut.px=260;dut.py=180;dut.banked_fuel=8;dut.fuel=0;
  send("e");advance;if(mode!=2)$fatal(1,"visual win transition");save("fixture_won");
  $display("GAME_EVIDENCE_PASS actual_mining pause damage failure win controlled_position_resources writes=%0d",writes);$finish;
 end
endmodule
