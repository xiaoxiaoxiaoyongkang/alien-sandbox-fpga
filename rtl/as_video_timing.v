`default_nettype none
module as_video_timing(
    input wire clk,rst,
    output reg [9:0] x,y,
    output wire de,hs,vs,vblank,frame_start
);
    assign de=(x<640 && y<480);
    assign hs=!(x>=656 && x<752);
    assign vs=!(y>=490 && y<492);
    assign vblank=(x==0 && y==480);
    assign frame_start=(x==0 && y==0);
    always @(posedge clk) begin
        if(rst) begin x<=0; y<=0; end
        else if(x==799) begin x<=0; y<=(y==524)?10'd0:y+1'b1; end
        else x<=x+1'b1;
    end
endmodule
`default_nettype wire
