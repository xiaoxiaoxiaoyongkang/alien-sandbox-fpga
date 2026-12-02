`default_nettype none
`include "as_config.vh"
`ifndef ASSET_ROOT
`define ASSET_ROOT "assets/"
`endif
module as_world #(parameter SEED_PREFIX="world_")(
    input wire clk, rst, restart,
    input wire vblank, step,
    input wire [14:0] display_addr,
    output wire [7:0] display_q,
    input wire [14:0] host_addr,
    output wire [7:0] host_q,
    input wire host_we,
    input wire [7:0] host_data,
    output wire busy,
    output reg initialized,
    output reg front,
    output reg [31:0] commits,
    output reg [31:0] last_step_cycles,
    input wire level_select,evac_active,input wire [6:0] lava_line
);
    localparam N=`AS_WORLD_N;
    localparam INIT_R=0, INIT_W=1, IDLE=2, READ_REQ=3, READ_CAP=4,
               RULE=5, WRITE=6, COMMIT=7;
    reg [3:0] state;
    wire [7:0] seed_q,seed_a,seed_b,d0,d1,h0,h1;
    assign seed_q=(level_select===1'b1)?seed_b:seed_a;
    reg [14:0] init_addr;
    reg phase;
    reg signed [9:0] bx, by;
    reg [3:0] ri;reg [1:0] wi;
    reg [7:0] qlm,qrm,qbl,qbr,qll,qrl;
    reg [7:0] qlt,qrt,qul,qur;
    reg [7:0] qa,qb,qc,qd,wa,wb,wc,wd;
    wire [7:0] na,nb,nc,nd;
    reg [31:0] cycles;
    reg [15:0] rng;
    reg signed[9:0] rx,ry;
    always @*begin
        rx=bx;ry=by;
        case(ri)
            1:rx=bx+1;
            2:ry=by+1;
            3:begin rx=bx+1;ry=by+1;end
            4:begin rx=bx-1;ry=by+1;end
            5:begin rx=bx+2;ry=by+1;end
            6:ry=by+2;
            7:begin rx=bx+1;ry=by+2;end
            8:begin rx=bx-1;ry=by+2;end
            9:begin rx=bx+2;ry=by+2;end
            10:rx=bx-1;
            11:rx=bx+2;
            12:ry=by-1;
            13:begin rx=bx+1;ry=by-1;end
            default:begin end
        endcase
    end
    wire signed [9:0] wx=bx+$signed({9'd0,wi[0]});
    wire signed [9:0] wy=by+$signed({9'd0,wi[1]});
    wire rvalid=(rx>=0 && rx<`AS_WORLD_W && ry>=0 && ry<`AS_WORLD_H);
    wire wvalid=(wx>=0 && wx<`AS_WORLD_W && wy>=0 && wy<`AS_WORLD_H);
    wire [14:0] ry_wide={7'd0,ry[7:0]},wy_wide={7'd0,wy[7:0]};
    wire [14:0] raddr=(ry_wide<<7)+(ry_wide<<5)+{7'd0,rx[7:0]};
    wire [14:0] waddr=(wy_wide<<7)+(wy_wide<<5)+{7'd0,wx[7:0]};
    wire [14:0] port_addr=(state==READ_REQ || state==READ_CAP) ? (rvalid?raddr:15'd0) : host_addr;
    wire [7:0] sim_q=front?h1:h0;
    wire [7:0] rule_data=(wi==0)?wa:(wi==1)?wb:(wi==2)?wc:wd;
    // Pressure vents rise with the evacuation line. Only AIR at vents becomes
    // lava; solid barriers and quenched rock persist, and ordinary CA spreads it.
    wire flood_vent=(wx>=2 && wx<=4)||(wx>=76 && wx<=80)||(wx>=156 && wx<=158);
    wire [7:0] write_data=(evac_active===1'b1 && wy>=lava_line && wy<103 && flood_vent && rule_data[3:0]==0)?8'd5:rule_data;
    wire loading=(state==INIT_R || state==INIT_W);
    wire [14:0] b0_addr=loading?init_addr:((state==WRITE && front)?waddr:port_addr);
    wire [14:0] b1_addr=loading?init_addr:((state==WRITE && !front)?waddr:port_addr);
    wire host_write=(state==IDLE && host_we && host_addr<N);
    wire b0_we=(state==INIT_W) || (state==WRITE && wvalid && front) || host_write;
    wire b1_we=(state==INIT_W) || (state==WRITE && wvalid && !front) || host_write;
    // Immutable base pad: world pixel y=40, x=16..65; also present in the v0.3 seed.
    wire [7:0] seed_data=(init_addr>=3208 && init_addr<=3232)?8'd6:seed_q;
    wire [7:0] bank_wdata=(state==INIT_W)?seed_data:host_write?host_data:write_data;
    assign display_q=front?d1:d0;
    assign host_q=sim_q;
    assign busy=(state!=IDLE);
    as_banked_memory #(.DEPTH(N),.INIT_PREFIX(SEED_PREFIX)) seed_storage(
        .clk(clk),.a_addr(init_addr),.a_we(1'b0),.a_data(8'd0),.a_q(seed_a),.b_addr(15'd0),.b_q());
    as_banked_memory #(.DEPTH(N),.INIT_PREFIX("level2_")) seed2_storage(
        .clk(clk),.a_addr(init_addr),.a_we(1'b0),.a_data(8'd0),.a_q(seed_b),.b_addr(15'd0),.b_q());
    as_banked_memory #(.DEPTH(N)) bank0_storage(clk,b0_addr,b0_we && !rst && !restart,bank_wdata,h0,display_addr,d0);
    as_banked_memory #(.DEPTH(N)) bank1_storage(clk,b1_addr,b1_we && !rst && !restart,bank_wdata,h1,display_addr,d1);
    as_material rules(qa,qb,qc,qd,rng[0],na,nb,nc,nd,qlm,qrm,qbl,qbr,qll,qrl,qlt,qrt,qul,qur,(commits[2:1]==0));
    always @(posedge clk) begin
        if (rst || restart) begin
            state<=INIT_R; init_addr<=0; initialized<=0; front<=0;
            phase<=0; bx<=0; by<=0; ri<=0; wi<=0;
            qa<=0; qb<=0; qc<=0; qd<=0;qlm<=6;qrm<=6;qbl<=6;qbr<=6;qll<=6;qrl<=6;qlt<=6;qrt<=6;qul<=6;qur<=6; wa<=0; wb<=0; wc<=0; wd<=0;
            cycles<=0; commits<=0; last_step_cycles<=0; rng<=16'hace1;
        end else begin
            if (state>=READ_REQ && state<=WRITE) cycles<=cycles+1;
            case(state)
                INIT_R: state<=INIT_W;
                INIT_W: if (init_addr==N-1) begin initialized<=1; state<=IDLE; end
                        else begin init_addr<=init_addr+1; state<=INIT_R; end
                IDLE: if(step) begin
                    bx<=phase?-10'sd1:10'sd0; by<=phase?-10'sd1:10'sd0;
                    ri<=0; cycles<=0; state<=READ_REQ;
                end
                READ_REQ: state<=READ_CAP;
                READ_CAP: begin
                    case(ri)
                        0: qa<=rvalid?sim_q:8'd6;
                        1: qb<=rvalid?sim_q:8'd6;
                        2: qc<=rvalid?sim_q:8'd6;
                        3: qd<=rvalid?sim_q:8'd6;
                        4: qlm<=rvalid?sim_q:8'd6;
                        5: qrm<=rvalid?sim_q:8'd6;
                        6: qbl<=rvalid?sim_q:8'd6;
                        7: qbr<=rvalid?sim_q:8'd6;
                        8: qll<=rvalid?sim_q:8'd6;
                        9: qrl<=rvalid?sim_q:8'd6;
                        10: qlt<=rvalid?sim_q:8'd6;
                        11: qrt<=rvalid?sim_q:8'd6;
                        12: qul<=rvalid?sim_q:8'd6;
                        13: qur<=rvalid?sim_q:8'd6;
                    endcase
                    if(ri==13) state<=RULE;
                    else begin ri<=ri+1; state<=READ_REQ; end
                end
                RULE: begin
                    wa<=na; wb<=nb; wc<=nc; wd<=nd; wi<=0;
                    rng<={rng[14:0],rng[15]^rng[13]^rng[12]^rng[10]};
                    state<=WRITE;
                end
                WRITE: if(wi!=3) wi<=wi+1;
                    else if(bx>=(phase?159:158)) begin
                        if(by>=(phase?(`AS_WORLD_H-1):(`AS_WORLD_H-2))) begin
                            last_step_cycles<=cycles+1; state<=COMMIT;
                        end else begin
                            bx<=phase?-10'sd1:10'sd0; by<=by+2; ri<=0; state<=READ_REQ;
                        end
                    end else begin bx<=bx+2; ri<=0; state<=READ_REQ; end
                COMMIT: if(vblank) begin
                    front<=~front; phase<=~phase; commits<=commits+1; state<=IDLE;
                end
                default: state<=INIT_R;
            endcase
        end
    end
endmodule
`default_nettype wire
