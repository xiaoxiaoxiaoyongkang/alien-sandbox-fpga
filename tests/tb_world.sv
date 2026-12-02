`timescale 1ns/1ps
`include "as_config.vh"
module tb_world;
    reg clk=0;always #5 clk=~clk;
    reg rst=1,restart=0,vblank=0,step=0,host_we=0;
    reg [14:0] da=0,ha=0;reg [7:0] hd=0;
    wire [7:0] dq,hq;wire busy,initialized,front;
    wire [31:0] commits,cycles;
    as_world dut(clk,rst,restart,vblank,step,da,dq,ha,hq,host_we,hd,busy,initialized,front,commits,cycles,1'b0,1'b0,7'd103);
    integer i,pass,count,timeout,writes;
    localparam EVEN_CYCLES=`AS_MATERIAL_CYCLES*(`AS_WORLD_W/2)*(`AS_WORLD_H/2);
    localparam ODD_CYCLES=`AS_MATERIAL_CYCLES*(`AS_WORLD_W/2+1)*(`AS_WORLD_H/2+1);
    integer visited[0:`AS_WORLD_N-1];reg tracking=0;
    reg [7:0] snapshot[0:`AS_WORLD_N-1];
    reg [7:0] expected[0:`AS_WORLD_N-1];
    task read_at(input integer address);
        begin @(negedge clk);da=address;@(negedge clk);end
    endtask
    always @(posedge clk) if(tracking && dut.state==6 && dut.wvalid) begin
        if(dut.waddr>=`AS_WORLD_N)$fatal(1,"write out of bounds");
        visited[dut.waddr]=visited[dut.waddr]+1;writes=writes+1;
    end
    function[7:0] at(input integer row,col);begin
        at=(row<0||row>=104||col<0||col>=160)?8'd6:snapshot[row*160+col];
    end endfunction
    always @(posedge clk)if(tracking && dut.state==5)begin
        if({dut.qa,dut.qb,dut.qc,dut.qd,dut.qlm,dut.qrm,dut.qbl,dut.qbr,dut.qll,dut.qrl} !==
           {at(dut.by,dut.bx),at(dut.by,dut.bx+1),at(dut.by+1,dut.bx),at(dut.by+1,dut.bx+1),
            at(dut.by+1,dut.bx-1),at(dut.by+1,dut.bx+2),at(dut.by+2,dut.bx),at(dut.by+2,dut.bx+1),
            at(dut.by+2,dut.bx-1),at(dut.by+2,dut.bx+2)})$fatal(1,"expanded physics neighbourhood mismatch %0d,%0d",dut.by,dut.bx);
    end
    initial begin
        $readmemh("assets/world.hex",expected);
        repeat(4)@(negedge clk);rst=0;
        wait(initialized);@(negedge clk);
        for(i=0;i<`AS_WORLD_N;i=i+1)begin
            read_at(i);
            if(dut.d0!==expected[i] || dut.d1!==expected[i])$fatal(1,"seed copy %0d",i);
        end
        ha=100;hd=8'd3;host_we=1;@(negedge clk);host_we=0;repeat(2)@(negedge clk);
        if(hq!=3||dut.h0!=3||dut.h1!=3)$fatal(1,"host edit");
        for(pass=0;pass<2;pass=pass+1) begin
            for(i=0;i<`AS_WORLD_N;i=i+1)begin read_at(i);visited[i]=0;snapshot[i]=dq;end
            writes=0;tracking=1;step=1;@(negedge clk);step=0;
            timeout=0;
            while(dut.state!=7)begin @(negedge clk);timeout=timeout+1;if(timeout>ODD_CYCLES)$fatal(1,"unbounded physics");end
            tracking=0;
            if(writes!=`AS_WORLD_N)$fatal(1,"coverage count %0d",writes);
            for(i=0;i<`AS_WORLD_N;i=i+1) begin
                if(visited[i]!=1)$fatal(1,"nonunique ownership %0d",i);
                read_at(i);if(dq!==snapshot[i])$fatal(1,"front changed before commit");
            end
            if(cycles!=(pass==0?EVEN_CYCLES:ODD_CYCLES))$fatal(1,"cycle budget: %0d",cycles);
            count=commits;
            repeat(5)@(negedge clk);
            if(commits!=count)$fatal(1,"spontaneous commit");
            vblank=1;@(negedge clk);vblank=0;
            if(commits!=pass+1)$fatal(1,"missing vblank commit");
        end
        restart=1;@(negedge clk);restart=0;wait(initialized);@(negedge clk);
        if(commits!=0 || front!=0)$fatal(1,"restart metadata");
        for(i=0;i<`AS_WORLD_N;i=i+1)begin
            read_at(i);if(dut.d0!==expected[i] || dut.d1!==expected[i])$fatal(1,"restart map %0d",i);
        end
        $display("WORLD_PASS ownership=%0d/both_phases even=%0d odd=%0d front_atomic restart",`AS_WORLD_N,EVEN_CYCLES,ODD_CYCLES);$finish;
    end
    initial begin #8000000;$fatal(1,"world timeout");end
endmodule
