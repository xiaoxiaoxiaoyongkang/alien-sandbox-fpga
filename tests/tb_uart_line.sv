`timescale 1ns/1ps
module tb_uart_line;
    reg clk=0;always #5 clk=~clk;
    reg rst=1,rx=1;wire [7:0] data;wire valid;wire [15:0] errors;
    as_uart_rx dut(clk,rst,rx,data,valid,errors);
    integer expected=0,received=0,i,j,group,period,phase=0;
    always @(negedge clk)if(valid)begin
        if(data!==expected[7:0])$fatal(1,"nominal line mismatch");
        received=received+1;expected=expected+1;
    end
    task symbol(input bit value);begin
        rx=value;
        if(group==0)begin period=(phase%4==3)?218:219;phase=phase+1;end
        else if(group==1)period=214;else period=224;
        repeat(period)@(negedge clk);
    end endtask
    initial begin
        repeat(5)@(negedge clk);rst=0;
        for(group=0;group<3;group=group+1)begin
            for(i=0;i<64;i=i+1)begin
                symbol(0);for(j=0;j<8;j=j+1)symbol(expected[j]);symbol(1);
                repeat(20)@(negedge clk);
            end
            rx=1;repeat(500)@(negedge clk);
        end
        if(received!=192 || errors!=0)$fatal(1,"nominal line byte count");
        $display("UART_LINE_PASS 25200000Hz fractional_sender fast_slow_2percent 192_bytes");$finish;
    end
endmodule
