`default_nettype none
// Echo means a byte reached the FPGA UART. It is not a gameplay/display ACK.
// Bounded FIFO absorbs phase differences; overflow is explicit, not silent.
module as_uart_echo #(parameter integer CLOCK_HZ=25200000,BAUD=115200)(
 input wire clk,rst,input wire[7:0] data,input wire valid,
 output wire tx,output reg[15:0] dropped
);
 reg[7:0] fifo[0:15];reg[3:0] rd,wr;reg[4:0] count;
 wire ready;wire pop=(count!=0 && ready);
 wire push=valid && (count<16 || pop);
 as_uart_tx #(.CLOCK_HZ(CLOCK_HZ),.BAUD(BAUD)) sender(clk,rst,fifo[rd],count!=0,ready,tx);
 always @(posedge clk)begin
  if(rst)begin rd<=0;wr<=0;count<=0;dropped<=0;end
  else begin
   if(push)begin fifo[wr]<=data;wr<=wr+1'b1;end
   if(pop)rd<=rd+1'b1;
   case({push,pop})2'b10:count<=count+1'b1;2'b01:count<=count-1'b1;default:begin end endcase
   if(valid && !push)dropped<=dropped+1'b1;
  end
 end
endmodule
`default_nettype wire
