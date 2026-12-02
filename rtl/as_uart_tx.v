`default_nettype none
module as_uart_tx #(parameter integer CLOCK_HZ=25200000,BAUD=115200)(
 input wire clk,rst,input wire[7:0] data,input wire valid,
 output wire ready,output reg tx
);
 localparam integer TICKS=(CLOCK_HZ+BAUD/2)/BAUD;
 reg busy;reg[15:0] count;reg[3:0] bitnum;reg[9:0] shift;
 assign ready=!busy || (count==0 && bitnum==9);
 always @(posedge clk)begin
  if(rst)begin busy<=0;count<=0;bitnum<=0;shift<=10'h3ff;tx<=1;end
  else if(ready)begin
   if(valid)begin busy<=1;shift<={1'b1,data,1'b0};tx<=0;bitnum<=0;count<=TICKS-1;end
   else begin busy<=0;tx<=1;end
  end else if(count!=0)count<=count-1'b1;
  else begin shift<={1'b1,shift[9:1]};tx<=shift[1];bitnum<=bitnum+1'b1;count<=TICKS-1;end
 end
endmodule
`default_nettype wire
