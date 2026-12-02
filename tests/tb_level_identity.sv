`timescale 1ns/1ps
`include "as_config.vh"
// Independent shape bins and actual game climb responses; placements below
// are controlled unit fixtures, separate from normal-key full mission tests.
module tb_level_identity;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
 reg[7:0] a[0:16639],b[0:16639],ram[0:16639];integer i,v,n,changed=0,solid_changed=0,oa=0,ob=0,sa=0,sb=0,checks=0;
 wire[14:0] addr;wire we,busy,restart,facing,ground;wire[7:0] data,py,ore;wire[8:0] px;
 wire[6:0] o2,power,hp,notice;wire[3:0] fuel;wire[2:0] tool,mode,pose;wire[1:0] aim,activity;wire[31:0] ticks;wire[15:0] cycles;wire[159:0] stats;
 as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,pose,stats,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
 always @(posedge clk)begin q<=ram[addr];if(we)ram[addr]<=data;end
 function solid(input[3:0] m);begin solid=(m==1 || m==2 || m==3 || m==6 || m==9);end endfunction
 task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
 task step;begin @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1600)$fatal(1,"level action budget");end repeat(2)@(negedge clk);end endtask
 task place(input integer xx,yy);begin @(negedge clk);dut.px=xx;dut.py=yy;dut.vy=0;dut.gravity_div=1;dut.grounded=0;dut.left_time=0;dut.right_time=0;dut.jump_pending=0;end endtask
 initial begin
  $readmemh("assets/world.hex",a);$readmemh("assets/level2.hex",b);
  for(i=0;i<16640;i=i+1)begin
   if(a[i]!=b[i])changed=changed+1;if(solid(a[i])!=solid(b[i]))solid_changed=solid_changed+1;
   if(a[i]==2)oa=oa+1;if(b[i]==2)ob=ob+1;if(a[i]==3)sa=sa+1;if(b[i]==3)sb=sb+1;
   ram[i]=(i/160==103)?6:0;
  end
  if(changed<4500 || solid_changed<3500)$fatal(1,"layout is only a cosmetic/small displacement change %0d %0d",changed,solid_changed);
  if(oa!=32 || ob!=32 || sa!=436 || sb!=436)$fatal(1,"new map changed finite mission budget");checks=checks+1;
  for(i=16384;i<16640;i=i+1)if(a[i]!==b[i])$fatal(1,"shared basement INIT source differs");checks=checks+1;
  for(v=0;v<2;v=v+1)begin
   @(negedge clk);rst=1;repeat(3)@(negedge clk);rst=0;if(v)send("l");send("e");
   place(288,120);send("w");step;
   if(v?(py!=118):(py!=120))$fatal(1,"right rift ladder not selected by actual game layout=%0d py=%0d",v,py);checks=checks+1;
   place(238,170);send("w");step;
   if(v?(py!=170):(py!=168))$fatal(1,"A ghost ladder active in B layout=%0d py=%0d",v,py);checks=checks+1;
  end
  $display("LEVEL_IDENTITY_PASS checks=%0d material_changed=%0d collision_changed=%0d shared_palette different_real_routes new_ladder_climbs old_ladder_removed",checks,changed,solid_changed);$finish;
 end
 initial begin #20000000;$fatal(1,"level identity watchdog");end
endmodule
