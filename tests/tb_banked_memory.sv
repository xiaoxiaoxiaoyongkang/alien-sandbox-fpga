`timescale 1ns/1ps
`include "as_config.vh"
module tb_banked_memory;
    reg clk=0;always #5 clk=~clk;
    reg[18:0] ra=0;wire[8:0] rq;
    reg[14:0] aa=0,ba=0;reg we=0;reg[7:0] wd=0;wire[7:0] aq,bq;
    reg[8:0] rom_expected[0:`AS_SCENE_PIXELS-1];
    reg[7:0] model[0:`AS_WORLD_N-1];reg known[0:`AS_WORLD_N-1];
    reg[31:0] rng=32'h10420300;
    integer i,rom_reads=0,ram_cycles=0;
    as_banked_memory #(.DATA_BITS(9),.ADDR_BITS(19),.DEPTH(`AS_SCENE_PIXELS),.INIT_PREFIX("scene_"))
        rom(.clk(clk),.a_addr(ra),.a_we(1'b0),.a_data(9'd0),.a_q(rq),.b_addr(19'd0),.b_q());
    as_banked_memory ram(clk,aa,we,wd,aq,ba,bq);
    task rom_read(input integer address);
        begin
            @(negedge clk);ra=address;@(posedge clk);#1;
            if(rq!==(address<`AS_SCENE_PIXELS?rom_expected[address]:9'd0))$fatal(1,"ROM latency/bank/address %0d",address);
            rom_reads=rom_reads+1;
        end
    endtask
    task ram_cycle(input integer a,b,input bit write_en,input[7:0] data);
        reg[7:0] expect_a,expect_b;reg check_a,check_b;
        begin
            @(negedge clk);aa=a;ba=b;we=write_en;wd=data;
            check_a=(a>=`AS_WORLD_N)||known[a];check_b=(b>=`AS_WORLD_N)||known[b];
            expect_a=a<`AS_WORLD_N?model[a]:0;expect_b=b<`AS_WORLD_N?model[b]:0;
            @(posedge clk);#1;
            if(check_a && aq!==expect_a)$fatal(1,"RAM A latency/read-first address %0d",a);
            // Cross-port read/write same-address collision is deliberately not a contract.
            if(check_b && !(write_en && a==b) && bq!==expect_b)$fatal(1,"RAM B address %0d",b);
            if(write_en && a<`AS_WORLD_N)begin model[a]=data;known[a]=1;end
            ram_cycles=ram_cycles+1;
        end
    endtask
    initial begin
        $readmemh("assets/scene_native.hex",rom_expected);
        for(i=0;i<`AS_WORLD_N;i=i+1)known[i]=0;
        for(i=0;i<`AS_SCENE_PIXELS;i=i+1)rom_read(i);
        rom_read(`AS_SCENE_PIXELS);rom_read(524287);rom_read(0);
        for(i=0;i<`AS_WORLD_N;i=i+1)ram_cycle(i,`AS_WORLD_N-1-i,1,(i^(i>>8))&255);
        for(i=0;i<20000;i=i+1)begin
            rng={rng[30:0],rng[31]^rng[21]^rng[1]^rng[0]};
            ram_cycle(rng[14:0],rng[30:16],rng[15],rng[23:16]);
        end
        we=0;
        for(i=0;i<`AS_WORLD_N;i=i+1)ram_cycle(i,`AS_WORLD_N-1-i,0,0);
        $display("BANKED_MEMORY_PASS rom_words=%0d ram_cycles=%0d bank_boundaries invalid_guard read_first",rom_reads,ram_cycles);$finish;
    end
    initial begin #4000000;$fatal(1,"banked memory timeout");end
endmodule
