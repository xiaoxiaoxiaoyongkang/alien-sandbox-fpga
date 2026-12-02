`default_nettype none
`ifndef ASSET_ROOT
`define ASSET_ROOT "assets/"
`endif
// One common clock. A is read/write, B is read-only. One-cycle read latency.
// Each explicit <=4096-word array fits a BRAM's native word geometry.
// Same-address A write/B read is not consumed by the world controller.
// No reset on memory data or read outputs: only synchronous writes alter RAM.
module as_banked_memory #(
    parameter DATA_BITS=8,
    parameter ADDR_BITS=15,
    parameter DEPTH=16640,
    parameter BANK_BITS=12,
    parameter INIT_PREFIX=""
)(
    input wire clk,
    input wire [ADDR_BITS-1:0] a_addr,
    input wire a_we,
    input wire [DATA_BITS-1:0] a_data,
    output wire [DATA_BITS-1:0] a_q,
    input wire [ADDR_BITS-1:0] b_addr,
    output wire [DATA_BITS-1:0] b_q
);
    localparam BANK_WORDS=1<<BANK_BITS;
    localparam BANKS=(DEPTH+BANK_WORDS-1)/BANK_WORDS;
    localparam SELECT_BITS=ADDR_BITS-BANK_BITS;
    wire [SELECT_BITS-1:0] a_bank=a_addr[ADDR_BITS-1:BANK_BITS];
    wire [SELECT_BITS-1:0] b_bank=b_addr[ADDR_BITS-1:BANK_BITS];
    wire a_valid=(a_addr<DEPTH), b_valid=(b_addr<DEPTH);
    reg [SELECT_BITS-1:0] a_bank_q,b_bank_q;
    reg a_valid_q,b_valid_q;
    wire [DATA_BITS-1:0] a_words[0:BANKS-1],b_words[0:BANKS-1];
    always @(posedge clk) begin
        a_bank_q<=a_bank;b_bank_q<=b_bank;
        a_valid_q<=a_valid;b_valid_q<=b_valid;
    end
    assign a_q=a_valid_q?a_words[a_bank_q]:{DATA_BITS{1'b0}};
    assign b_q=b_valid_q?b_words[b_bank_q]:{DATA_BITS{1'b0}};
    genvar g;
    generate for(g=0;g<BANKS;g=g+1)begin:banks
        localparam WORDS=(g==BANKS-1)?DEPTH-g*BANK_WORDS:BANK_WORDS;
        localparam [7:0] TENS=8'd48+g/10,ONES=8'd48+g%10;
        (* ram_style="block", rom_style="block" *) reg [DATA_BITS-1:0] mem[0:WORDS-1];
        reg [DATA_BITS-1:0] qa,qb;
        if(INIT_PREFIX!="")begin:load_rom
            initial $readmemh({`ASSET_ROOT,INIT_PREFIX,TENS,ONES,".hex"},mem);
        end
        always @(posedge clk) begin
            if(a_valid && a_bank==g)begin
                qa<=mem[a_addr[BANK_BITS-1:0]];
                if(a_we)mem[a_addr[BANK_BITS-1:0]]<=a_data;
            end
            if(b_valid && b_bank==g)qb<=mem[b_addr[BANK_BITS-1:0]];
        end
        assign a_words[g]=qa;assign b_words[g]=qb;
    end endgenerate
endmodule
`default_nettype wire
