`default_nettype none
module as_uart_rx #(
    parameter integer CLOCK_HZ=25200000,
    parameter integer BAUD=115200
)(input wire clk,rst,rx, output reg [7:0] data, output reg valid,
  output reg [15:0] errors);
    localparam integer TICKS=(CLOCK_HZ+BAUD/2)/BAUD;
    (* ASYNC_REG="TRUE" *) reg [1:0] sync;
    reg [1:0] state;
    reg [15:0] count;
    reg [2:0] bitnum;
    reg [7:0] shift;
    always @(posedge clk) begin
        if(rst) sync<=2'b11; else sync<={sync[0],rx};
    end
    always @(posedge clk) begin
        if(rst) begin state<=0; count<=0; bitnum<=0; shift<=0; data<=0; valid<=0; errors<=0; end
        else begin
            valid<=0;
            case(state)
                0: if(!sync[1]) begin count<=TICKS/2-1; state<=1; end
                1: if(count!=0) count<=count-1;
                   else if(!sync[1]) begin count<=TICKS-1; bitnum<=0; state<=2; end
                   else state<=0;
                2: if(count!=0) count<=count-1;
                   else begin
                       shift[bitnum]<=sync[1]; count<=TICKS-1;
                       if(bitnum==7) state<=3; else bitnum<=bitnum+1;
                   end
                3: if(count!=0) count<=count-1;
                   else begin
                       if(sync[1]) begin data<=shift; valid<=1; end
                       else errors<=errors+1;
                       state<=0;
                   end
            endcase
        end
    end
endmodule
`default_nettype wire
