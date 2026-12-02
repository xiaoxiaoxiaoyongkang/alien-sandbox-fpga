`timescale 1ns/1ps
module tb_uart_echo;
 reg clk=0;always #5 clk=~clk;reg rst=1,valid=0;reg[7:0] data=0;
 wire tx;wire[15:0] dropped;wire[7:0] echoed;wire echoed_valid;wire[15:0] errors;
 as_uart_echo dut(clk,rst,data,valid,tx,dropped);
 as_uart_rx monitor(clk,rst,tx,echoed,echoed_valid,errors);
 integer i,received=0;
 always @(negedge clk)if(echoed_valid)begin
  if(echoed!==received[7:0])$fatal(1,"UART echo order %0d got %h",received,echoed);
  received=received+1;
 end
 initial begin
  repeat(4)@(negedge clk);rst=0;
  // Continuous 8-N-1 rate, all 256 byte values and FIFO wrap.
  for(i=0;i<256;i=i+1)begin
   data=i;valid=1;@(negedge clk);valid=0;repeat(2189)@(negedge clk);
  end
  repeat(4400)@(negedge clk);
  if(received!=256 || dropped!=0 || errors!=0)$fatal(1,"UART echo continuity n=%0d dropped=%0d errors=%0d",received,dropped,errors);
  rst=1;repeat(3)@(negedge clk);rst=0;
  for(i=0;i<40;i=i+1)begin data=i;valid=1;@(negedge clk);end
  valid=0;@(negedge clk);
  if(dropped==0)$fatal(1,"UART echo overflow must be visible");
  $display("UART_ECHO_PASS continuous_bytes=256 baud_divisor=219 fifo_wrap overflow_counted reset_idle");$finish;
 end
 initial begin #12000000;$fatal(1,"UART echo timeout");end
endmodule
