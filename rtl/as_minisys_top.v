`default_nettype none
module as_minisys_top(
    input wire clk_100m,reset_high,uart_rx,
    output wire uart_tx,
    output wire [3:0] vga_r,vga_g,vga_b,
    output wire vga_hsync,vga_vsync,
    output wire buzzer
);
    wire sys_clk,clk,locked;
    sf_minisys_clock u_clock(clk_100m,reset_high,sys_clk,clk,locked);
    (* ASYNC_REG="TRUE" *) reg [2:0] reset_sync=3'b111;
    wire asynchronous_reset=reset_high | !locked;
    always @(posedge clk or posedge asynchronous_reset) begin
        if(asynchronous_reset) reset_sync<=3'b111;
        else reset_sync<={reset_sync[1:0],1'b0};
    end
    // Keep the final reset synchronous. In particular, no BRAM write-enable
    // is gated directly by an asynchronously set/reset flop (REQP-1839).
    reg core_reset=1'b1;
    always @(posedge clk) core_reset<=reset_sync[2];
    wire rst=core_reset;
    wire [7:0] key;
    wire valid;
    wire [15:0] uart_errors;
    as_uart_rx receiver(clk,rst,uart_rx,key,valid,uart_errors);
    wire [11:0] rgb;
    wire de;
    wire [31:0] commits,cycles;
    wire core_buzzer;
    as_core core(clk,rst,valid,key,rgb,vga_hsync,vga_vsync,de,commits,cycles,core_buzzer);
    assign buzzer=core_buzzer && locked && !reset_high;
    assign vga_r=rgb[11:8];assign vga_g=rgb[7:4];assign vga_b=rgb[3:0];
    wire[15:0] echo_dropped;
    as_uart_echo echo_link(clk,rst,key,valid,uart_tx,echo_dropped);
endmodule
`default_nettype wire
