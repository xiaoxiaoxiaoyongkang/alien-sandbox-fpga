`timescale 1ns/1ps
module tb_uart;
    reg clk=0;always #5 clk=~clk;
    reg rst=1,rx=1;wire [7:0] data;wire valid;wire [15:0] errors;
    as_uart_rx #(.CLOCK_HZ(1843200),.BAUD(115200)) dut(clk,rst,rx,data,valid,errors);
    integer received=0,expected=0,i,j;
    always @(negedge clk)if(valid)begin
        if(data!==expected[7:0])$fatal(1,"UART data %h expected %h",data,expected);
        received=received+1;expected=expected+1;
    end
    task bit_send(input bit value);begin rx=value;repeat(16)@(negedge clk);end endtask
    task byte_send(input [7:0] v,input bit good_stop);begin
        bit_send(0);for(j=0;j<8;j=j+1)bit_send(v[j]);bit_send(good_stop);
    end endtask
    initial begin
        repeat(5)@(negedge clk);rst=0;
        rx=0;repeat(2)@(negedge clk);rx=1;repeat(32)@(negedge clk);
        if(received!=0)$fatal(1,"false start accepted");
        for(i=0;i<256;i=i+1)byte_send(i,1);
        repeat(24)@(negedge clk);
        if(received!=256)$fatal(1,"UART missing bytes %0d",received);
        byte_send(8'h55,0);rx=1;repeat(48)@(negedge clk);
        if(received!=256 || errors!=1)$fatal(1,"framing error handling");
        $display("UART_PASS 256_bytes false_start bad_stop");$finish;
    end
endmodule
