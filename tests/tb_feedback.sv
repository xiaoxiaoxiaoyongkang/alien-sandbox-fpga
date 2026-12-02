`timescale 1ns/1ps
module tb_feedback;
 reg[9:0] x=0,y=0;reg[8:0] px=80;reg[7:0] py=80;reg face=1;reg[1:0] aim=0;reg[2:0] tool=0,mode=1;
 reg[6:0] oxygen=100;reg[3:0] fuel=0;reg[31:0] ticks=0;reg[159:0] stats=0;wire valid;wire[11:0] color;
 integer i,j,checks=0,count;
 as_game_feedback dut(x,y,px,py,face,aim,tool,mode,oxygen,fuel,ticks,stats,valid,color);
 task pixel(input integer xx,yy,input[11:0] c);begin x=xx;y=yy;#1;if(!valid || color!==c)$fatal(1,"feedback pixel %0d,%0d got=%h valid=%b expected=%h",x,y,color,valid,c);checks=checks+1;end endtask
 initial begin
  count=0;for(j=192;j<208;j=j+1)for(i=176;i<188;i=i+1)begin x=i;y=j;#1;if(valid)count=count+1;end
  if(count!=52)$fatal(1,"3x4 footprint perimeter");checks=checks+1;
  tool=4;pixel(176,204,12'h9cd);pixel(187,219,12'h9cd);tool=0;
  aim=1;pixel(164,176,12'h9cd);pixel(175,191,12'h9cd);aim=2;pixel(164,220,12'h9cd);aim=0;
  stats[118:116]=3;stats[134]=1;stats[126:119]=46;stats[133:127]=42;pixel(184,200,12'hfff);
  stats=0;stats[53]=1;pixel(314,214,12'h275);ticks=8;pixel(314,214,12'h7fa);
  stats=0;stats[7:4]=8;pixel(548,402,12'h7fa);
  stats=0;oxygen=20;ticks=0;pixel(0,40,12'hf33);oxygen=100;stats[64]=1;ticks=8;pixel(639,400,12'hf33);
  stats[142:136]=93;pixel(32,404,12'hf63);
  stats=0;stats[135]=1;ticks=8;pixel(168,176,12'hfd8);
  stats=0;fuel=4;ticks=8;pixel(156,199,12'hfe9);fuel=0;
  mode=4;x=0;y=40;#1;if(valid)$fatal(1,"feedback during pause");checks=checks+1;
  $display("FEEDBACK_PASS checks=%0d actual_pixels footprint hit_white green_camp ship_ready low_oxygen alarm_pressure pause",checks);$finish;
 end
endmodule
