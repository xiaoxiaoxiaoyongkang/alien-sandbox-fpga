`timescale 1ns/1ps
`include "as_config.vh"
// Real double-buffered world: basin containment, mined bank and viscosity.
module tb_liquids;
 reg clk=0;always #5 clk=~clk;reg rst=1,vblank=0,step=0,we=0;
 reg[14:0] da=0,ha=0;reg[7:0] hd=0;
 wire[7:0] dq,hq;wire busy,initialized,front;wire[31:0] commits,cycles;
 as_world #(.SEED_PREFIX("physics_")) dut(clk,rst,1'b0,vblank,step,da,dq,ha,hq,we,hd,busy,initialized,front,commits,cycles,1'b0,1'b0,7'd103);
 reg[7:0] samples[0:`AS_WORLD_N-1];
 integer early_spill;
 integer i,r,c,k,t,mode=0,nlava,nwater,checks=0,spill,lava_sum,water_sum,lo,hi;
 always @(posedge clk)if(dut.state==6 && dut.wvalid)begin
  if(dut.bank_wdata[3:0]==5)nlava=nlava+1;
  if(dut.bank_wdata[3:0]==4)nwater=nwater+1;
 end
 task put(input integer row,col,input[7:0] value);begin
  @(negedge clk);ha=row*160+col;hd=value;we=1;@(negedge clk);we=0;
 end endtask
 task advance;begin
  nlava=0;nwater=0;@(negedge clk);step=1;@(negedge clk);step=0;t=0;
  while(dut.state!=7)begin @(negedge clk);t=t+1;if(t>`AS_MATERIAL_MAX_CYCLES)$fatal(1,"liquid cycle budget");end
  if((mode==1 && (nlava!=160 || nwater!=208)) || (mode==2 && (nlava!=4 || nwater!=4)))
   $fatal(1,"liquid mass changed lava=%0d water=%0d mode=%0d",nlava,nwater,mode);
  checks=checks+1;vblank=1;@(negedge clk);vblank=0;repeat(2)@(negedge clk);
 end endtask
 task scan;begin
  nlava=0;nwater=0;spill=0;lava_sum=0;water_sum=0;lo=104;hi=-1;
  for(i=0;i<`AS_WORLD_N;i=i+1)begin
   @(negedge clk);da=i;@(negedge clk);
   samples[i]=dq;
   if(^dq===1'bx)$fatal(1,"liquid world X");
   if(dq[3:0]==5)begin nlava=nlava+1;lava_sum=lava_sum+i/160;if(i%160>=100)spill=spill+1;if(i/160<lo)lo=i/160;if(i/160>hi)hi=i/160;end
   if(dq[3:0]==4)begin nwater=nwater+1;water_sum=water_sum+i/160;end
  end
 end endtask
 initial begin
  repeat(4)@(negedge clk);rst=0;wait(initialized);scan;
  if(nlava!=160 || nwater!=208)$fatal(1,"liquid seed quantity");
  mode=1;for(k=0;k<96;k=k+1)advance;scan;
  if(nlava!=160 || spill!=0 || lo<94 || hi>102)$fatal(1,"lava escaped intact bowl");
  $writememh("build/reports/liquids_intact.hex",samples);
  // Only delete rock; do not silently delete liquid while opening the bank.
  for(r=96;r<=101;r=r+1)for(c=95;c<=104;c=c+1)begin
   @(negedge clk);da=r*160+c;@(negedge clk);if(dq[3:0]==1)put(r,c,0);
  end
  for(k=0;k<96;k=k+1)advance;scan;
  if(nlava!=160 || spill<2)$fatal(1,"viscous lava did not escape mined bank: spill=%0d",spill);
  early_spill=spill;$display("LIQUID_SPILL_EARLY updates=96 spill=%0d",spill);
  $writememh("build/reports/liquids_open96.hex",samples);
  for(k=0;k<96;k=k+1)advance;scan;
  if(nlava!=160 || spill<=early_spill)$fatal(1,"lava outflow stalled early=%0d late=%0d",early_spill,spill);
  $writememh("build/reports/liquids_open192.hex",samples);
  $display("LIQUID_BASIN grains=%0d spill=%0d intact_updates=96 opened_updates=192",nlava,spill);
  mode=0;
  for(i=0;i<`AS_WORLD_N;i=i+1)put(i/160,i%160,(i/160==30 || i/160==45)?6:0);
  for(r=10;r<14;r=r+1)begin put(r,20,4);put(r,60,5);end
  mode=2;for(k=0;k<12;k=k+1)advance;scan;
  if(nlava!=4 || nwater!=4 || water_sum-lava_sum<4)$fatal(1,"lava must descend more slowly than water lava_sum=%0d water_sum=%0d",lava_sum,water_sum);
  $display("LIQUIDS_PASS conserved_updates=%0d viscosity_water_row_sum=%0d lava_row_sum=%0d basin_mining",checks,water_sum,lava_sum);$finish;
 end
 initial begin #450000000;$fatal(1,"liquids timeout");end
endmodule
