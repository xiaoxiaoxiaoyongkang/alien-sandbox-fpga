`timescale 1ns/1ps
`include "as_config.vh"
module tb_game;
    reg clk=0;always #5 clk=~clk;
    reg rst=1,tick=0,wb=0,cv=0;reg [7:0] cmd=0;
    wire [14:0] addr;reg [7:0] q;wire we;wire [7:0] data;
    wire busy,restart;wire [8:0] px;wire [7:0] py,ore;wire facing,ground;
    wire [6:0] o2,power,hp;wire [3:0] fuel;wire [2:0] tool,mode;
    wire [31:0] ticks;wire [15:0] cycles;
    wire [1:0] aim;
    wire [6:0] notice;
    wire [1:0] activity;wire [2:0] actor_pose;
    reg [7:0] ram[0:`AS_WORLD_N-1];integer i,j,n,origin,min_y,checks=0;
    as_game dut(clk,rst,tick,wb,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,actor_pose, ,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
    always @(posedge clk)begin q<=ram[addr];if(we)begin if(addr>=`AS_WORLD_N)$fatal(1,"edit OOB");ram[addr]<=data;end end
    task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
    task game_tick;begin
        @(negedge clk);tick=1;@(negedge clk);tick=0;
        n=0;while(busy)begin @(negedge clk);n=n+1;if(n>1000)$fatal(1,"game unbounded");end
        repeat(2)@(negedge clk);
    end endtask
    task reset_game;begin
        rst=1;repeat(3)@(negedge clk);rst=0;send(13);
    end endtask
    initial begin
        for(i=0;i<`AS_WORLD_N;i=i+1)ram[i]=(i/160>=18)?8'd1:8'd0;
        for(i=8;i<=32;i=i+1)ram[18*160+i]=6;
        repeat(3)@(negedge clk);rst=0;
        if(mode!=0)$fatal(1,"title");send(13);if(mode!=1)$fatal(1,"start");checks=checks+1;
        repeat(14)game_tick;
        if(py!=22 || !ground)$fatal(1,"floor collision y=%0d grounded=%b",py,ground);checks=checks+1;
        origin=px;send("d");repeat(4)game_tick;
        if(px-origin!=6)$fatal(1,"single tap must travel 6 pixels");checks=checks+1;
        reset_game;repeat(14)game_tick;
        for(i=0;i<8;i=i+1)begin send("d");game_tick;end
        if(px!=64)$fatal(1,"walk %0d",px);send("x");checks=checks+1;
        for(i=0;i<18;i=i+1)ram[i*160+40]=1;
        repeat(10)begin send("d");game_tick;end
        if(px>72)$fatal(1,"tunneled through wall %0d",px);checks=checks+1;
        send("x");origin=py;min_y=py;send("w");
        for(i=0;i<24;i=i+1)begin game_tick;if(py<min_y)min_y=py;end
        if(origin-min_y!=20)$fatal(1,"jump apex %0d, expected 20",origin-min_y);checks=checks+1;
        send("p");j=px;repeat(4)game_tick;
        if(mode!=4 || px!=j)$fatal(1,"pause");send("p");checks=checks+1;
        for(i=30;i<56;i=i+1)for(j=45;j<56;j=j+1)ram[i*160+j]=0;
        @(negedge clk);dut.px=99;dut.py=85;dut.vy=0;dut.grounded=0;
        send("w");game_tick;if(py>=85)$fatal(1,"ladder climb");checks=checks+1;
        // Rule fixtures isolate mining accounting from level traversal.
        reset_game;repeat(14)game_tick;
        for(j=0;j<4;j=j+1)begin
            for(i=11;i<=14;i=i+1)begin ram[i*160+24]=2;ram[i*160+25]=2;ram[i*160+26]=2;end
            send("j");game_tick;
        end
        if(ore!=16 || fuel!=4 || power!=98)$fatal(1,"full cargo must preserve ore and power ore=%0d fuel=%0d power=%0d",ore,fuel,power);checks=checks+1;
        send("e");game_tick;if(o2!=100 || power!=100)$fatal(1,"base refill");checks=checks+1;
        @(negedge clk);dut.py=8;dut.energy=37;dut.use_time=0;dut.vy=0;
        send("e");game_tick;if(power!=37)$fatal(1,"airborne refill accepted");checks=checks+1;
        @(negedge clk);dut.px=80;dut.py=22;dut.energy=100;dut.vy=0;dut.use_time=0;
        send("k");send("j");game_tick;
        if(ram[18*160+42]!=0 || power!=99)$fatal(1,"downward excavation cell=%h power=%0d xy=%0d,%0d brush=%0d use=%0d",ram[18*160+42],power,px,py,dut.brush,dut.use_time);
        // A 3-cell brush needs overlapping strokes for the 4-cell-wide body.
        dut.px=82;send("j");game_tick;
        repeat(8)game_tick;if(py<=22)$fatal(1,"player could not enter overlapped mined shaft");checks=checks+1;
        send("e");game_tick;if(mode!=1)$fatal(1,"remote escape accepted");
        @(negedge clk);dut.px=260;dut.py=180;dut.fuel=3;
        send("e");game_tick;if(mode!=1 || notice==0)$fatal(1,"missing fuel feedback");checks=checks+1;
        dut.banked_fuel=8;send("e");game_tick;if(mode!=2)$fatal(1,"escape victory");checks=checks+1;
        send("r");if(mode!=0 || ore!=0 || fuel!=0 || !restart)$fatal(1,"restart");checks=checks+1;
        reset_game;dut.oxygen=0;dut.second_div=29;game_tick;
        if(mode!=3)$fatal(1,"oxygen loss");checks=checks+1;
        reset_game;dut.health=2;ram[15*160+22]=5;game_tick;
        if(mode!=3)$fatal(1,"lava loss");checks=checks+1;
        $display("GAME_PASS checks=%0d",checks);$finish;
    end
endmodule
