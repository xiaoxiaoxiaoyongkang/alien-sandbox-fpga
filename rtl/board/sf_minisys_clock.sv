`timescale 1ns/1ps
`default_nettype none
// 100MHz input -> 630MHz VCO -> 25.2MHz pixel clock.
// This uses the installed Xilinx UNISIM model in vendor simulation.
module sf_minisys_clock(
    input wire clk_100m, reset_high,
    output wire sys_clk, pixel_clk, locked
);
    wire input_clock, feedback, feedback_buffered, pixel_unbuffered;
    IBUF input_buffer(.I(clk_100m), .O(input_clock));
    BUFG system_buffer(.I(input_clock), .O(sys_clk));
    MMCME2_BASE #(
        .BANDWIDTH("OPTIMIZED"), .CLKIN1_PERIOD(10.0),
        .DIVCLK_DIVIDE(10), .CLKFBOUT_MULT_F(63.0),
        .CLKOUT0_DIVIDE_F(25.0), .STARTUP_WAIT("FALSE")
    ) mmcm(
        .CLKIN1(sys_clk), .CLKFBIN(feedback_buffered), .RST(reset_high), .PWRDWN(1'b0),
        .CLKFBOUT(feedback), .CLKFBOUTB(), .CLKOUT0(pixel_unbuffered), .CLKOUT0B(),
        .CLKOUT1(), .CLKOUT1B(), .CLKOUT2(), .CLKOUT2B(), .CLKOUT3(), .CLKOUT3B(),
        .CLKOUT4(), .CLKOUT5(), .CLKOUT6(), .LOCKED(locked)
    );
    BUFG feedback_buffer(.I(feedback), .O(feedback_buffered));
    BUFG pixel_buffer(.I(pixel_unbuffered), .O(pixel_clk));
endmodule
`default_nettype wire
