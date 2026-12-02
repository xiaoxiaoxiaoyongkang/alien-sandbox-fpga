`timescale 1ns/1ps
// The same host TX byte+ms recording can drive the real core. Host timestamps
// cannot reproduce USB enumeration or measure actual FPGA arrival latency.
module tb_input_replay;
 reg clk=0;always #20 clk=~clk;reg rst=1,cv=0;reg[7:0] command=0;
 wire[11:0] rgb;wire hs,vs,de;wire[31:0] commits,cycles;
 as_core dut(clk,rst,cv,command,rgb,hs,vs,de,commits,cycles, );
 reg[55:0] events[0:65535];integer fd,index=0,sent=0,expected=-1;reg[47:0] elapsed=0;reg started=0;string file_name;
 initial begin
  if(!$value$plusargs("TRACE=%s",file_name))begin file_name="build/reports/replay_trace.hex";expected=4;end
  if($value$plusargs("EXPECT_MODE=%d",expected))begin end
  $readmemh(file_name,events);repeat(6)@(negedge clk);rst=0;
  wait(dut.initialized);@(negedge clk);started=1;
 end
 always @(negedge clk)if(started)begin
  cv=0;
  if(events[index]==56'hffffffffffffff)begin
   if(expected>=0 && (dut.mode!=expected || dut.game_busy))$fatal(1,"trace did not reach expected state");
   $display("INPUT_REPLAY_PASS bytes=%0d cycles=%0d host_timestamp_trace actual_core_no_USB_reproduction",sent,elapsed);$finish;
  end else if(elapsed>=events[index][55:8])begin
   command=events[index][7:0];cv=1;sent=sent+1;index=index+1;
  end
  elapsed=elapsed+1'b1;
 end
 initial begin #120000000;$fatal(1,"input trace replay watchdog");end
endmodule
