`timescale 1ns/1ps
// Clock abstraction only: this does NOT validate MMCM hardware frequency.
module sf_minisys_clock(input wire clk_100m,reset_high,
    output wire sys_clk,output reg pixel_clk=0,output wire locked);
    reg force_unlock=0;
    assign sys_clk=clk_100m;assign locked=!reset_high && !force_unlock;
    always #20 pixel_clk=~pixel_clk;
endmodule
module tb_top_reset;
    reg clk=0;always #5 clk=~clk;
    reg reset=1,rx=1;
    wire tx,beep;wire[3:0] r,g,b;wire hs,vs;integer bit_index;
    as_minisys_top dut(clk,reset,rx,tx,r,g,b,hs,vs,beep);
    task send_start;begin
        @(negedge dut.clk);rx=0;repeat(219)@(negedge dut.clk);
        for(bit_index=0;bit_index<8;bit_index=bit_index+1)begin
            rx=(8'h65>>bit_index)&1;repeat(219)@(negedge dut.clk);
        end
        rx=1;repeat(219)@(negedge dut.clk);
    end endtask
    initial begin
        repeat(10)@(negedge clk);reset=0;
        wait(dut.core.world.initialized);repeat(3)@(negedge dut.clk);
        if(dut.core_reset!==0 || tx!==1 || beep!==0)$fatal(1,"top startup");
        send_start;wait(beep===1);
        if(dut.core.game.player.mode!=1)$fatal(1,"UART-to-game-to-buzzer chain");
        reset=1;#1;
        if(beep!==0)$fatal(1,"external reset did not silence output");
        if(dut.core_reset!==0)$fatal(1,"RAM-facing reset asserted asynchronously");
        @(posedge dut.clk);#1;if(dut.core_reset!==1)$fatal(1,"sync reset not asserted");
        @(negedge dut.clk);reset=0;
        wait(dut.core.world.initialized);repeat(4)@(negedge dut.clk);
        dut.u_clock.force_unlock=1;#1;
        if(beep!==0)$fatal(1,"lock loss did not silence buzzer");
        if(dut.core_reset!==0)$fatal(1,"lock loss reached RAM asynchronously");
        @(posedge dut.clk);#1;if(dut.core_reset!==1)$fatal(1,"lock loss reset missing");
        repeat(5)@(negedge dut.clk);dut.u_clock.force_unlock=0;
        wait(dut.core.world.initialized);
        $display("TOP_RESET_PASS UART_start_buzzer synchronous_RAM_reset external_reset PLL_lock_loss");$finish;
    end
    initial begin #8000000;$fatal(1,"top reset timeout");end
endmodule
