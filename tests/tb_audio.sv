`timescale 1ns/1ps
module tb_audio;
 reg clk=0;always #5 clk=~clk;reg rst=1,mute=0,paused=0;reg[3:0] event_id=0;
 wire buzzer,active,board_buzzer,board_active;
 integer i,n,k,checks=0,ms,half;
 as_audio #(.CLOCK_HZ(100000)) dut(clk,rst,mute,paused,event_id,buzzer,active);
 as_audio #(.CLOCK_HZ(25200000)) board_rate(clk,rst,mute,paused,event_id,board_buzzer,board_active);
 task pulse(input[3:0] id);begin @(negedge clk);event_id=id;@(negedge clk);event_id=0;end endtask
 task clear;begin @(negedge clk);paused=1;@(negedge clk);paused=0;if(active || buzzer || board_active || board_buzzer)$fatal(1,"pause failed to silence");end endtask
 initial begin
  repeat(3)@(negedge clk);rst=0;
  if(active || buzzer)$fatal(1,"audio not idle after reset");
  pulse(3);half=100000/(2*1850);
  repeat(half-1)begin @(negedge clk);if(buzzer)$fatal(1,"early tone edge");end
  @(negedge clk);if(!buzzer)$fatal(1,"missing first half-period");
  repeat(half)@(negedge clk);if(buzzer)$fatal(1,"bad 50-percent duty");checks=checks+1;clear;
  // Production-clock divider: 880Hz, 14318 clocks per half-wave.
  pulse(2);half=25200000/(2*880);
  repeat(half-1)begin @(negedge clk);if(board_buzzer)$fatal(1,"production divider early");end
  @(negedge clk);if(!board_buzzer)$fatal(1,"production divider missing edge");
  repeat(half)@(negedge clk);if(board_buzzer)$fatal(1,"production duty");checks=checks+1;clear;
  for(i=1;i<=15;i=i+1)begin
   case(i)1:ms=270;2:ms=75;3:ms=22;4:ms=160;5:ms=250;6:ms=380;
    7:ms=200;8:ms=240;9,10:ms=580;11:ms=45;12:ms=720;13:ms=140;14:ms=65;15:ms=215;default:ms=1;endcase
   pulse(i);n=0;
   while(active)begin @(negedge clk);n=n+1;if(n>ms*100+2)$fatal(1,"unbounded audio id=%0d",i);end
   if(n!=ms*100 || buzzer)$fatal(1,"effect duration id=%0d cycles=%0d expected=%0d",i,n,ms*100);
   checks=checks+1;clear;
  end
  pulse(3);pulse(7);if(dut.effect!=7)$fatal(1,"hurt did not preempt mining");
  pulse(3);if(dut.effect!=7)$fatal(1,"mining preempted hurt");
  pulse(9);if(dut.effect!=9)$fatal(1,"loss did not preempt hurt");checks=checks+1;
  clear;repeat(500)@(negedge clk);if(active || buzzer)$fatal(1,"pause replayed stale event");checks=checks+1;
  pulse(10);@(negedge clk);mute=1;@(negedge clk);
  if(active || buzzer)$fatal(1,"mute did not silence immediately");pulse(4);mute=0;
  repeat(500)@(negedge clk);if(active || buzzer)$fatal(1,"unmute replayed queued event");checks=checks+1;
  pulse(3);repeat(500)pulse(3);n=1000;
  while(active)begin @(negedge clk);n=n+1;if(n>2202)$fatal(1,"dense mining extended audio indefinitely");end
  if(n!=2200)$fatal(1,"dense low-priority events reset duration n=%0d",n);checks=checks+1;
  pulse(0);if(active)$fatal(1,"invalid event sounded");checks=checks+1;
  $display("AUDIO_PASS checks=%0d voices=1 production_half_period=14318 dense_coalescing pause_mute_no_replay durations_bounded",checks);$finish;
 end
 initial begin #10000000;$fatal(1,"audio watchdog");end
endmodule
