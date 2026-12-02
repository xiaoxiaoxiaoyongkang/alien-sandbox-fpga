`timescale 1ns/1ps
module tb_mission_markers;
 reg[9:0] x=0,y=0;reg[3:0] bank=0,amount=0;reg relay=0;reg[8:0] dx=0;reg[7:0] dy=0;
 reg[31:0] ticks=0;wire valid;wire[6:0] color;integer checks=0;
 as_mission_markers dut(x,y,bank,relay,dx,dy,amount,ticks,valid,color);
 task pixel(input integer xx,yy,input integer expected);begin
  x=xx;y=yy;#1;if(expected<0)begin if(valid)$fatal(1,"extra marker %0d,%0d",x,y);end
  else if(!valid || color!=expected)$fatal(1,"marker pixel %0d,%0d got=%0d expected=%0d",x,y,color,expected);
  checks=checks+1;
 end endtask
 initial begin
  pixel(314,214,108);pixel(313,214,-1);bank=2;pixel(314,214,123);pixel(319,214,127);
  relay=1;pixel(314,214,30);pixel(319,230,110);pixel(308,243,110);
  dx=100;dy=100;amount=3;pixel(208,244,127);pixel(203,247,126);pixel(204,248,119);
  ticks=8;pixel(203,247,127);amount=0;pixel(203,247,-1);
  dx=511;dy=255;amount=4;pixel(633,430,127);pixel(638,443,127);pixel(639,443,-1);
  dx=0;dy=0;ticks=0;pixel(8,46,127);pixel(3,49,126);pixel(2,49,-1);
  $display("MISSION_MARKERS_PASS pixels=%0d locked_unlocked_active rescue_blink quantity_zero screen_clamps",checks);$finish;
 end
endmodule
