`timescale 1ns/1ps
// Controlled terrain/actor fixtures. RAM is synchronous like the world port.
module tb_enemies;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,reset_run=0,start=0,enable=1,level=0;reg[3:0] bank=0;
 reg[8:0] px=40;reg[7:0] py=26;reg[31:0] shot=0;reg[7:0] q;
 wire[14:0] addr;wire busy,done,hit,charge,spawn,kill;wire[1:0] alive;wire[2:0] kills;
 wire[63:0] actors;wire[15:0] cycles;reg[7:0] ram[0:16639];
 integer i,n,j,checks=0,hits=0,charges=0,spawns=0,events=0,fd;reg[63:0] saved;
 reg[159:0] stats;
 as_enemies dut(clk,rst,reset_run,start,enable,level,bank,px,py,shot,addr,q,busy,done,hit,charge,spawn,kill,alive,kills,actors,cycles);
 always @(posedge clk)begin q<=ram[addr];if(hit)hits=hits+1;if(charge)charges=charges+1;if(spawn)spawns=spawns+1;if(kill)events=events+1;end
 task step;begin
  @(negedge clk);start=1;@(negedge clk);start=0;n=0;
  while(busy)begin @(negedge clk);n=n+1;if(n>200)$fatal(1,"AI budget");end
  repeat(2)@(negedge clk);
 end endtask
 task arena;begin for(i=0;i<16640;i=i+1)ram[i]=(i/160==69 || i/160==80)?6:0;end endtask
 task fresh;begin @(negedge clk);reset_run=1;@(negedge clk);reset_run=0;end endtask
 task save(input string name);begin
  $writememh({"build/reports/",name,"_world.hex"},ram);
  stats=0;stats[7:4]=4;stats[153:151]=kills;stats[155:154]=alive;
  fd=$fopen({"build/reports/",name,"_state.json"},"w");
  $fwrite(fd,"{\"px\":%0d,\"py\":%0d,\"facing\":1,\"mode\":1,\"aim\":0,\"ticks\":0,\"notice\":0,\"health\":100,\"hurt\":0,\"oxygen\":100,\"energy\":90,\"ore\":16,\"fuel\":0,\"tool\":0,\"pose\":0,\"ready\":1,\"controlled_fixture\":true,\"run_stats\":%0d,\"enemies\":%0d}\n",px,py,stats,actors);$fclose(fd);
 end endtask
 initial begin
  arena;repeat(4)@(negedge clk);rst=0;step;
  if(alive!=0 || spawns!=0)$fatal(1,"spawn before BANK4");checks=checks+1;
  bank=4;step;if(alive!=3 || spawns!=1 || !actors[31] || !actors[63])$fatal(1,"visible spawn");checks=checks+1;
  save("fixture_crawlers");
  saved=actors;repeat(12)step;if(actors[8:0]>=saved[8:0] || actors[16:9]!=128)$fatal(1,"dry patrol gravity");checks=checks+1;
  // Chase an actual nearby hero, then block the requested 1px move.
  px=280;py=124;step;step;step;
  if(!actors[19])$fatal(1,"no near chase");checks=checks+1;
  for(j=0;j<6;j=j+1)ram[(64+j)*160+((actors[8:0]+8)/2)]=6;
  saved=actors;repeat(8)step;if(actors[8:0]!=saved[8:0])$fatal(1,"crossed wall");checks=checks+1;
  arena;px=actors[8:0];py=128;step;if(hits==0)$fatal(1,"contact did no damage request");checks=checks+1;
  px=40;py=26;hits=0;step;if(hits!=0)$fatal(1,"base unsafe");checks=checks+1;
  // A normal stroke's area, not a radius around the hero, hits one creature.
  shot={6'd0,8'd128,(actors[8:0]-9'd8),2'd0,3'd0,1'b1,1'b1,1'b0,1'b1};
  step;if(actors[18:17]!=2 || charges!=1)$fatal(1,"drill/one unpaid charge");checks=checks+1;
  save("fixture_enemy_hit");
  shot[1]=1;step;if(actors[18:17]!=1 || charges!=1)$fatal(1,"double billed terrain hit");
  step;if(alive[0] || kills!=1 || events!=1)$fatal(1,"drill kill count");checks=checks+1;shot=0;
  // Lava is an actual world contact and makes a placed pool a tactical weapon.
  for(j=0;j<30;j=j+1)ram[((actors[48:41]+j/5*2)/2)*160+(actors[40:32]+j%5*2)/2]=5;
  step;if(alive!=0 || kills!=2)$fatal(1,"lava did not kill crawler");checks=checks+1;
  save("fixture_lava_kill");
  // Pause cancels staged results, including damage/charges; no partial commit.
  fresh;arena;px=252;py=128;step;saved=actors;hits=0;
  @(negedge clk);start=1;@(negedge clk);start=0;repeat(40)@(negedge clk);enable=0;
  repeat(200)@(negedge clk);if(actors!=saved || hit || charge || hits!=0)$fatal(1,"paused AI committed");checks=checks+1;
  enable=1;fresh;arena;step;
  // Fire drains HP on its slower pulse. Water reduces horizontal speed.
  for(i=64;i<69;i=i+1)for(j=118;j<134;j=j+1)ram[i*160+j]=8'hf7;
  repeat(20)step;if(alive[0] || kills==0)$fatal(1,"fire ignored");checks=checks+1;
  fresh;arena;for(j=0;j<30;j=j+1)ram[(64+j/5)*160+126+j%5]=6;
  step;if(alive[0] || kills==0)$fatal(1,"buried creature survives");checks=checks+1;
  fresh;arena;for(i=64;i<69;i=i+1)for(j=118;j<134;j=j+1)ram[i*160+j]=4;
  px=280;py=128;step;saved=actors;repeat(6)step;
  if(actors[8:0]-saved[8:0]>1)$fatal(1,"water slowdown missing");checks=checks+1;
  enable=0;saved=actors;repeat(10)step;if(actors!=saved)$fatal(1,"terminal freeze");checks=checks+1;
  $display("ENEMIES_PASS checks=%0d synchronous_world patrol chase collision contact drill paid_once lava fire burial water pause freeze",checks);$finish;
 end
 initial begin #3000000;$fatal(1,"enemy watchdog");end
endmodule
