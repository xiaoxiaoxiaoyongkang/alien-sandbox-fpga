`timescale 1ns/1ps
`include "as_config.vh"
// Run the actual double-buffered world, not a separately coded CA model.
module tb_flow;
 reg clk=0;always #5 clk=~clk;reg rst=1,vblank=0,step=0,host_we=0;
 reg[14:0] da=0,ha=0;reg[7:0] hd=0;
 wire[7:0] dq,hq;wire busy,initialized,front;wire[31:0] commits,cycles;
 as_world dut(clk,rst,1'b0,vblank,step,da,dq,ha,hq,host_we,hd,busy,initialized,front,commits,cycles,1'b0,1'b0,7'd103);
 integer i,j,n,kind,count,minrow,maxrow,mincol,maxcol,checks=0;
 task put(input integer row,col,input[7:0] value);begin
  @(negedge clk);ha=row*160+col;hd=value;host_we=1;@(negedge clk);host_we=0;
 end endtask
 task wipe;begin
  for(i=0;i<`AS_WORLD_N;i=i+1)put(i/160,i%160,(i/160==30 || i/160==45)?6:0);
 end endtask
 task advance(input integer times);integer k,t;begin
  for(k=0;k<times;k=k+1)begin
   @(negedge clk);step=1;@(negedge clk);step=0;t=0;
   while(dut.state!=7)begin @(negedge clk);t=t+1;if(t>`AS_MATERIAL_MAX_CYCLES)$fatal(1,"flow update exceeded budget");end
   vblank=1;@(negedge clk);vblank=0;repeat(2)@(negedge clk);
  end
 end endtask
 task measure(input integer material);begin
  count=0;minrow=104;maxrow=-1;mincol=160;maxcol=-1;
  for(j=0;j<`AS_WORLD_N;j=j+1)begin
   @(negedge clk);da=j;@(negedge clk);
   if(^dq===1'bx)$fatal(1,"flow world contains X");
   if(dq[3:0]==material)begin
    count=count+1;
    if(j/160<minrow)minrow=j/160;if(j/160>maxrow)maxrow=j/160;
    if(j%160<mincol)mincol=j%160;if(j%160>maxcol)maxcol=j%160;
   end
  end
 end endtask
 initial begin
  repeat(4)@(negedge clk);rst=0;wait(initialized);@(negedge clk);
  wipe;for(i=10;i<15;i=i+1)put(i,20,3);
  advance(40);measure(3);
  if(count!=5 || maxrow<28 || maxrow>=30 || maxcol-mincol<1)$fatal(1,"sand did not fall/pile naturally n=%0d rows=%0d..%0d cols=%0d..%0d",count,minrow,maxrow,mincol,maxcol);
  checks=checks+1;
  for(i=12;i<=28;i=i+1)put(30,i,0);
  advance(32);measure(3);
  if(count!=5 || minrow<31 || maxrow<43 || maxrow>=45)$fatal(1,"unsupported sand did not cascade through mined opening");checks=checks+1;
  wipe;for(i=14;i<18;i=i+1)put(i,20,4);
  advance(40);measure(4);
  if(count!=4 || maxrow<28 || maxrow>=30 || maxcol-mincol<2)$fatal(1,"water did not descend and spread");checks=checks+1;
  wipe;put(10,20,4);put(10,21,5);put(11,20,6);put(11,21,6);
  advance(1);measure(4);if(count!=0)$fatal(1,"quench left water");
  measure(5);if(count!=0)$fatal(1,"quench left lava");
  @(negedge clk);da=10*160+21;@(negedge clk);if(dq[3:0]!=1)$fatal(1,"quenched lava must form stone");checks=checks+1;
  $display("FLOW_PASS scenarios=%0d sand_fall_pile unsupported_cascade water_spread quench mass_conserved",checks);$finish;
 end
 initial begin #220000000;$fatal(1,"flow scenario timeout");end
endmodule
