`default_nettype none
`include "as_config.vh"
// Four 160x4 row banks: previous/current/next plus one staging row.
// Main BRAM read port is prefetched, not replicated for four neighbours.
// Prime after front-bank changes; stream the row two ahead during active scan.
module as_scene_cache(
    input wire clk,rst,
    input wire [9:0] x,y,
    input wire initialized,front,editing,
    output reg [14:0] address,
    input wire [7:0] data,
    output wire [3:0] cell_type,neighbours,ore_neighbours,
    output reg ready
);
    (* ram_style="distributed" *) reg [3:0] rows0[0:159],rows1[0:159],rows2[0:159],rows3[0:159];
    reg [1:0] state,current_bank,write_bank;
    reg [7:0] fetch_row,fetch_col;
    reg priming,need_prime,front_d;
    wire scene=(y>=32 && y<448 && x<640);
    wire [7:0] row=(y-32)>>2;
    wire [7:0] col=x[9:2];
    // Keep RAM reads explicit. Vivado 2023.2 lost the memory data connection
    // when the arrays were read indirectly through the old at() function.
    wire [7:0] east_col=(col<159)?col+8'd1:8'd159;
    wire [7:0] west_col=(col>0 && col<160)?col-8'd1:8'd0;
    wire [7:0] safe_col=(col<160)?col:8'd0;
    reg [3:0] c,n,e,s,w;
    always @* begin
        c=0;n=6;e=6;s=6;w=6;
        case(current_bank)
            0:begin c=rows0[safe_col];n=rows3[safe_col];s=rows1[safe_col];e=rows0[east_col];w=rows0[west_col];end
            1:begin c=rows1[safe_col];n=rows0[safe_col];s=rows2[safe_col];e=rows1[east_col];w=rows1[west_col];end
            2:begin c=rows2[safe_col];n=rows1[safe_col];s=rows3[safe_col];e=rows2[east_col];w=rows2[west_col];end
            3:begin c=rows3[safe_col];n=rows2[safe_col];s=rows0[safe_col];e=rows3[east_col];w=rows3[west_col];end
        endcase
        if(row==0)n=6;
        if(row==103)s=6;
        if(col==0)w=6;
        if(col>=159)e=6;
    end
    function [3:0] family;
        input[3:0] material;
        begin family=(material==1 || material==2 || material==6)?4'd1:material;end
    endfunction
    assign cell_type=scene && ready?c:4'd0;
    // N,E,S,W are bits 0,1,2,3 respectively.
    assign neighbours={family(w)==family(c),family(s)==family(c),family(e)==family(c),family(n)==family(c)};
    assign ore_neighbours={w==2,s==2,e==2,n==2};
    always @* address=({7'd0,fetch_row}<<7)+({7'd0,fetch_row}<<5)+{7'd0,fetch_col};
    always @(posedge clk)begin
        front_d<=front;
        if(rst)begin state<=0;current_bank<=0;write_bank<=0;fetch_row<=0;fetch_col<=0;ready<=0;need_prime<=1;priming<=0;front_d<=0;end
        else if(!initialized || front!=front_d || (editing && y>=480))begin state<=0;current_bank<=0;ready<=0;need_prime<=1;end
        else begin
            if(x==0 && y==480)begin ready<=0;need_prime<=1;state<=0;end
            else case(state)
                0:begin
                    if(need_prime && y>=480)begin
                        priming<=1;fetch_row<=0;fetch_col<=0;write_bank<=0;current_bank<=0;state<=1;
                    end else if(ready && scene && x==1 && y[1:0]==0 && row<102)begin
                        priming<=0;fetch_row<=row+8'd2;fetch_col<=0;write_bank<=current_bank+2'd2;state<=1;
                    end
                end
                1:state<=2; // registered BRAM output must settle before capture
                2:begin
                    case(write_bank)0:rows0[fetch_col]<=data[3:0];1:rows1[fetch_col]<=data[3:0];2:rows2[fetch_col]<=data[3:0];3:rows3[fetch_col]<=data[3:0];endcase
                    if(fetch_col==159)begin
                        if(priming && fetch_row<2)begin fetch_row<=fetch_row+1'b1;write_bank<=write_bank+1'b1;fetch_col<=0;state<=1;end
                        else begin state<=0;if(priming)begin ready<=1;need_prime<=0;end end
                    end else begin fetch_col<=fetch_col+1'b1;state<=1;end
                end
                default:state<=0;
            endcase
            // Rotate during blanking, before the next world's first pixel.
            if(ready && y>=32 && y<447 && y[1:0]==3 && x==798)current_bank<=current_bank+1'b1;
        end
    end
endmodule
`default_nettype wire
