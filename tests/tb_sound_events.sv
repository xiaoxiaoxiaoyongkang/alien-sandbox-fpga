`timescale 1ns/1ps
module tb_sound_events;
 reg clk=0;always #5 clk=~clk;reg rst=1,cv=0;reg[7:0] command=0;
 reg[2:0] mode=0;reg[8:0] px=40;reg[7:0] py=18;reg ground=1;
 reg[6:0] hp=100,o2=100;reg[3:0] fuel=0;reg[159:0] stats=0;
 reg we=0;reg[7:0] q=2,data=0;wire[3:0] event_id;wire muted;integer checks=0;
 as_sound_events dut(clk,rst,cv,command,mode,px,py,ground,hp,o2,fuel,stats,we,q,data,event_id,muted);
 task edge_check(input[3:0] expected);begin @(negedge clk);if(event_id!==expected)$fatal(1,"sound event got=%0d expected=%0d",event_id,expected);checks=checks+1;end endtask
 initial begin
  repeat(3)@(negedge clk);rst=0;mode=1;edge_check(1);edge_check(0);
  command="j";cv=1;edge_check(0);cv=0;
  we=1;edge_check(3);we=0;edge_check(0);
  fuel=1;edge_check(4);edge_check(0);
  stats[7:4]=2;edge_check(6);stats[7:4]=3;edge_check(5);
  stats[53]=1;edge_check(13);
  py=17;ground=0;edge_check(2);
  o2=20;edge_check(8);o2=19;edge_check(0);
  hp=92;fuel=2;edge_check(7);
  mode=3;edge_check(9);command="d";cv=1;edge_check(0);cv=0;edge_check(0);
  command="m";cv=1;edge_check(0);if(!muted)$fatal(1,"M mute not accepted in terminal");cv=0;
  edge_check(0);command="M";cv=1;edge_check(0);cv=0;if(muted)$fatal(1,"M unmute failed");
  mode=0;edge_check(0);mode=1;edge_check(1);mode=2;edge_check(10);edge_check(0);
  mode=0;edge_check(0);mode=1;edge_check(1);stats[64]=1;edge_check(12);edge_check(0);
  stats[135]=1;edge_check(14);edge_check(0);stats[135]=0;stats[28:16]=2;edge_check(15);edge_check(0);
  stats[28:16]=3;edge_check(0);stats[28:16]=4;edge_check(15);mode=4;stats[28:16]=6;edge_check(0);
  $display("SOUND_EVENTS_PASS checks=%0d committed_edits state_edges bank_thresholds injury_priority terminal_once mute_toggle",checks);$finish;
 end
 initial begin #100000;$fatal(1,"sound events watchdog");end
endmodule
