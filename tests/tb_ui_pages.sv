`timescale 1ns/1ps
module tb_ui_pages;
 reg[9:0] x=0,y=0;reg[2:0] mode=3;reg[159:0] stats=0;reg[6:0] notice=0;
 wire[6:0] ch;wire[2:0] row,col;wire valid,sx,sy;integer i,checks=0;
 as_ui_text dut(x,y,7'd100,7'd100,7'd100,8'd12,4'd3,3'd0,mode,2'd0,notice,ch,row,col,valid,sx,sy,stats);
 task line(input integer xx,yy,input[127:0] expected);reg[7:0] c;begin
  for(i=0;i<16;i=i+1)begin
   x=xx+i*12;y=yy;#1;c=expected[127-i*8-:8];
   if(c!=32 && (!valid || ch!=c[6:0]))$fatal(1,"UI page text mismatch mode=%0d xy=%0d,%0d expected=%c got=%c",mode,x,y,c,ch);
  end
  checks=checks+1;
 end endtask
 initial begin
  stats={32'd0,3'd1,13'd1234,8'd2,4'd5,4'd0};stats[63:61]=3;
  line(224,136,"KILLED BY LAVA  ");line(224,176,"TIME 1234S      ");line(224,208,"DEATHS 002      ");line(224,240,"ORE 012         ");line(224,312,"SCORE 0090      ");line(224,344,"DROP 3 SAVED 5  ");
  x=230;y=454;#1;if(valid)$fatal(1,"terminal still advertises tools");
  stats[31:29]=3;line(224,136,"OUT OF OXYGEN   ");mode=2;line(224,136,"MISSION SUCCESS ");
  line(512,8,"BANK 5/8        ");
  mode=1;line(576,454,"C3/4            ");notice=90;stats[57:54]=1;line(224,38,"CARGO FULL: E   ");
  stats[57:54]=2;stats[60:58]=3;stats[7:4]=7;line(224,38,"STORED +3 B7/8  ");
  stats[57:54]=4;line(224,38,"LAVA STOPS BUGS ");
  line(224,62,"HP O2 PWR FULL  ");
  stats[57:54]=9;line(224,38,"SHIP: BANK8 ONLY");line(224,62,"GO BASE/CAMP E  ");
  stats[57:54]=11;line(224,38,"SUPPLIES FULL   ");
  stats[57:54]=12;line(224,38,"LAND ON BASE PAD");
  notice=0;stats=0;line(224,62,"GO BASE: E STORE");
  stats[7:4]=4;line(224,62,"GO CAMP: E STORE");
  stats[153:151]=2;stats[155:154]=3;line(480,62,"KILLS2 BUGS2    ");
  stats[153:151]=0;stats[155:154]=0;line(480,62,"KILLS0 BUGS0    ");
  line(32,116,"BASE E          ");line(280,248,"CAMP E          ");line(504,376,"SHIP E          ");
  mode=1;notice=0;stats=1;line(224,38,"R AGAIN TO RESET");
  stats=4;line(8,38,"M SOUND OFF     ");
  mode=0;x=230;y=268;#1;if(valid)$fatal(1,"old duplicate ASCII help survives Chinese title tile");
  $display("UI_PAGES_PASS checks=%0d terminal_only_restart death_reason run_statistics hero_hp_label",checks);$finish;
 end
endmodule
