`timescale 1ns/1ps
module tb_overhead_hp;
 reg clk=0;always #5 clk=~clk;reg rst=1;
 reg[9:0] x=10,y=10;reg ide=1,ihs=1,ivs=1,ready=1;
 reg[8:0] px=40;reg[7:0] py=18;reg facing=1;
 reg[6:0] health=100;reg[2:0] mode=1;reg[31:0] ticks=0;
 wire[11:0] rgb;wire ohs,ovs,ode;
 reg[11:0] pal[0:127];reg[5:0] bg[0:266239];
 reg[2:0] dh=7,dv=7,dd=0;integer age=0,pixels=0,scenarios=0,xx,yy,n;
 integer bx,by,fill,index;reg flashing=0;
 as_renderer dut(clk,rst,x,y,ide,ihs,ivs,ready,4'd0,4'd0,4'd0,
  px,py,facing,7'd100,7'd100,health,8'd0,4'd0,3'd0,mode,2'd0,7'd90,3'd0,ticks,rgb,ohs,ovs,ode, 64'd0,64'd0);
 // A continuously running scoreboard verifies the unchanged three-stage IO.
 always @(posedge clk)begin
  dh<={dh[1:0],ihs};dv<={dv[1:0],ivs};dd<={dd[1:0],ide};
  if(rst)age=0;else age=age+1;
  #1;if(!rst && age>=3)begin
   if({ohs,ovs,ode}!=={dh[2],dv[2],dd[2]})$fatal(1,"HP overlay broke three-stage HS/VS/DE");
   if(!ode && rgb!==0)$fatal(1,"HP visible in blanking");
  end
 end
 task pixel(input integer ax,ay,input[11:0] expected);begin
  @(negedge clk);x=ax;y=ay;repeat(4)@(posedge clk);#2;
  if(rgb!==expected)$fatal(1,"overhead HP pixel %0d,%0d health=%0d px=%0d py=%0d got=%h expected=%h",ax,ay,health,px,py,rgb,expected);
  pixels=pixels+1;
 end endtask
 task bar;begin
  bx=2*px+8-14;if(bx<0)bx=0;if(bx>612)bx=612;
  by=2*py+20;if(by<34)by=34;if(by>440)by=440;
  fill=(health>100?100:health)*24/100;
  for(yy=0;yy<6;yy=yy+1)for(xx=0;xx<28;xx=xx+1)begin
   index=0;
   if(xx==0 || xx==27 || yy==0 || yy==5)index=(flashing || (health<=30 && ticks[4]))?119:127;
   else if(xx>=2 && xx<26 && yy>=2 && yy<4)begin
    index=108;
    if(xx-2<fill)index=flashing?127:health<=30?(ticks[4]?119:126):health<=50?126:123;
   end
   if(flashing && (bx+xx<3 || bx+xx>=637 || by+yy<35 || by+yy>=445))index=119;
   pixel(bx+xx,by+yy,pal[index]);
  end
  scenarios=scenarios+1;
 end endtask
 task frame_boundary;begin
  @(negedge clk);x=0;y=0;@(negedge clk);x=1;y=0;
 end endtask
 initial begin
  $readmemh("assets/palette.hex",pal);$readmemh("assets/background_native.hex",bg);
  repeat(4)@(negedge clk);rst=0;
  bar;health=50;bar;health=29;bar;ticks=16;bar;health=0;bar;health=1;bar;health=127;bar;
  health=100;ticks=0;px=120;py=70;bar;facing=0;bar;py=50;bar;
  // The former position now shows the actual background, not an orphan bar.
  pixel(74,56,pal[bg[(56-32)*640+74]]);
  // Both screen corners, vertical clipping and HUD separation.
  px=0;py=0;bar;pixel(20,31,pal[110]);
  px=319;py=220;bar;pixel(620,448,pal[110]);
  // Notice banner intersects this bar: HP must remain visible above it.
  px=150;py=10;bar;
  // Real frame boundaries trigger and retire damage feedback.
  px=120;py=70;health=50;frame_boundary;frame_boundary;flashing=1;bar;
  repeat(12)frame_boundary;flashing=0;bar;
  // Modal panels occlude bars inside them; bars remain on visible world edges.
  px=0;py=18;mode=4;bar;mode=3;health=0;bar;
  px=120;py=70;pixel(234,160,pal[0]);mode=4;pixel(234,160,pal[0]);
  mode=0;health=100;pixel(234,160,pal[0]);
  mode=1;ready=0;pixel(234,160,pal[0]);ready=1;
  // Vary sync and blanking on adjacent clocks while bar geometry is active.
  for(n=0;n<100;n=n+1)begin @(negedge clk);x=234+n%28;y=160+n%6;ide=n%3!=0;ihs=n%5!=0;ivs=n%7!=0;end
  repeat(4)@(negedge clk);
  $display("OVERHEAD_HP_PASS pixels=%0d scenarios=%0d hp100_50_29_0 movement_jump_facing_edges_notice_damage_pause_fail three_stage_sync",pixels,scenarios);$finish;
 end
endmodule
