`timescale 1ns/1ps
`include "as_config.vh"
module tb_game_stress;
    reg clk=0;always #5 clk=~clk;
    reg rst=1,tick=0,cv=0;reg[7:0] cmd=0,q;
    wire [14:0] addr;wire we;wire [7:0] data;wire busy,restart;
    wire[8:0] px;wire[7:0] py,ore;wire facing,ground;
    wire[6:0] o2,power,hp;wire[3:0] fuel;wire[2:0] tool,mode;
    wire[31:0] ticks;wire[15:0] cycles;
    wire[1:0] aim;
    wire[6:0] notice;
    wire [1:0] activity;wire [2:0] actor_pose;
    reg[7:0] ram[0:`AS_WORLD_N-1];reg[31:0] rng=32'h5a17b00b;
    integer i,n,steps=0,writes=0;
    as_game dut(clk,rst,tick,1'b0,cv,cmd,addr,q,we,data,busy,restart,px,py,facing,o2,power,hp,ore,fuel,tool,mode,aim,notice,ground,ticks,cycles,activity,actor_pose, ,3'd0,2'd0,1'b0,1'b0,1'b0,1'b0,);
    always @(posedge clk)begin
        q<=ram[addr];
        if(we)begin
            if(addr>=`AS_WORLD_N || power>100)$fatal(1,"bad edit");
            ram[addr]<=data;writes=writes+1;
        end
    end
    task send(input[7:0] c);begin @(negedge clk);cmd=c;cv=1;@(negedge clk);cv=0;end endtask
    initial begin
        for(i=0;i<`AS_WORLD_N;i=i+1)ram[i]=(i/160>=`AS_WORLD_H-4 || i%160==0 || i%160==159)?6:0;
        repeat(3)@(negedge clk);rst=0;send(13);
        for(i=0;i<20000;i=i+1)begin
            rng={rng[30:0],rng[31]^rng[21]^rng[1]^rng[0]};
            if(mode==2 || mode==3)begin send("r");send(13);end
            else case(rng[4:0])
                0,1,2,3,4,5:send("a");6,7,8,9,10,11:send("d");
                12,13,14,15:send("w");16,17,18,19:send("j");
                20:send("1");21:send("2");22:send("3");23:send("4");24:send("5");
                25:send("p");26:send("e");27:begin send("r");send(13);end
                28:send(8'hff);29:send("i");30:send("k");31:send("f");default:send("x");
            endcase
            @(negedge clk);tick=1;@(negedge clk);tick=0;n=0;
            while(busy)begin
                @(negedge clk);n=n+1;
                if(n%17==0)begin cv=1;cmd=rng[n%24]?"i":"k";end
                else cv=0;
                if(n>1000)$fatal(1,"stuck game state");
            end
            cv=0;
            if(^({px,py,o2,power,hp,fuel,tool,mode})===1'bx)$fatal(1,"unknown game state");
            if(px>312 || py>`AS_WORLD_H*2-14 || o2>100 || power>100 || hp>100 || fuel>4 || tool>5 || mode>4)
                $fatal(1,"range violation at step %0d",i);
            steps=steps+1;
        end
        $display("GAME_STRESS_PASS steps=%0d edits=%0d bounded_progress",steps,writes);$finish;
    end
endmodule
