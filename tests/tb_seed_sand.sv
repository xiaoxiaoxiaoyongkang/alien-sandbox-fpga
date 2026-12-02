`timescale 1ns/1ps
`include "as_config.vh"
// The unmodified ROM seed and actual banked RTL engine, through public ports.
module tb_seed_sand;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,restart=0,vblank=0,step=0,we=0;
 reg[14:0] da=0,ha=0;reg[7:0] hd=0;
 wire[7:0] dq,hq;wire busy,initialized,front;wire[31:0] commits,cycles;
 as_world #(.SEED_PREFIX("physics_")) dut(clk,rst,restart,vblank,step,da,dq,ha,hq,we,hd,busy,initialized,front,commits,cycles,1'b0,1'b0,7'd103);
 reg[7:0] seed[0:`AS_WORLD_N-1],snapshot[0:`AS_WORLD_N-1];
 integer i,r,c,k,count,below,changed,top,lo,hi,minrow,maxrow;
 task scan;begin
  count=0;below=0;changed=0;minrow=104;maxrow=-1;
  for(i=0;i<`AS_WORLD_N;i=i+1)begin
   @(negedge clk);da=i;@(negedge clk);
   if(^dq===1'bx)$fatal(1,"seed sand X at %0d",i);
   snapshot[i]=dq;
   if((dq[3:0]==3)!=(seed[i][3:0]==3))changed=changed+1;
   if(dq[3:0]==3)begin
    count=count+1;if(i/160>=48)below=below+1;
    if(i/160<minrow)minrow=i/160;if(i/160>maxrow)maxrow=i/160;
   end
  end
  if(count!=412)$fatal(1,"real seed lost grains: %0d",count);
 end endtask
 task surface;begin
  lo=104;hi=0;
  for(c=110;c<=158;c=c+1)begin
   top=104;
   for(r=0;r<48;r=r+1)if(snapshot[r*160+c][3:0]==3 && top==104)top=r;
   if(top!=104)begin if(top<lo)lo=top;if(top>hi)hi=top;end
  end
  if(lo<26 || hi-lo<5 || hi>47)$fatal(1,"opening heap lacks natural sloping surface rows=%0d..%0d",lo,hi);
  for(r=0;r<103;r=r+1)for(c=0;c<160;c=c+1)
   if(snapshot[r*160+c][3:0]==3 && snapshot[(r+1)*160+c][3:0]==0)$fatal(1,"opening heap has unsupported grain");
 end endtask
 task advance;integer t;begin
  @(negedge clk);step=1;@(negedge clk);step=0;t=0;
  while(dut.state!=7)begin @(negedge clk);t=t+1;if(t>`AS_MATERIAL_MAX_CYCLES)$fatal(1,"seed update budget");end
  if(cycles!=137280 && cycles!=141669)$fatal(1,"seed cycle mismatch");
  vblank=1;@(negedge clk);vblank=0;repeat(2)@(negedge clk);
 end endtask
 initial begin
  $readmemh("assets/physics_seed.hex",seed);
  repeat(4)@(negedge clk);rst=0;wait(initialized);scan;surface;
  if(changed!=0)$fatal(1,"initial world differs from seed");
  for(k=0;k<128;k=k+1)begin
   advance;scan;
   if(changed!=0 || below!=0)$fatal(1,"settled seed moves/leaks at step %0d changes=%0d below=%0d",k,changed,below);
   surface;
  end
  // Mine an eight-cell shaft through the real thick platform into its cavern.
  for(r=48;r<=58;r=r+1)for(c=130;c<=137;c=c+1)begin
   @(negedge clk);ha=r*160+c;hd=0;we=1;@(negedge clk);we=0;
  end
  for(k=0;k<96;k=k+1)begin advance;scan;end
  if(below<40 || maxrow<59 || changed<80)$fatal(1,"real reservoir did not collapse below mined floor: below=%0d maxrow=%0d changed=%0d",below,maxrow,changed);
  $display("SEED_SAND_COLLAPSE grains=%0d below_old_floor=%0d deepest_row=%0d changed_cells=%0d",count,below,maxrow,changed);
  @(negedge clk);restart=1;@(negedge clk);restart=0;wait(initialized);scan;surface;
  if(changed!=0)$fatal(1,"restart failed to restore settled bed");
  $display("SEED_SAND_PASS grains=412 settled_updates=128 collapse_updates=96 mass_checked_every_commit restart_seed");$finish;
 end
 initial begin #450000000;$fatal(1,"seed sand timeout");end
endmodule
