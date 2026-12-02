`default_nettype none
`include "as_config.vh"
(* use_dsp="no" *)
module as_game(
    input wire clk,rst,tick,world_busy,
    input wire command_valid,
    input wire [7:0] command,
    output reg [14:0] mem_addr,
    input wire [7:0] mem_q,
    output wire mem_we,
    output wire [7:0] mem_data,
    output reg busy,restart_world,
    output reg [8:0] px,
    output reg [7:0] py,
    output reg facing,
    output reg [6:0] oxygen,energy,health,
    output reg [7:0] ore,
    output reg [3:0] fuel,
    output reg [2:0] tool,mode,
    output reg [1:0] aim,
    output reg [6:0] notice_ticks,
    output reg grounded,
    output reg [31:0] ticks,
    output reg [15:0] action_cycles,
    output wire [1:0] activity,
    output wire [2:0] actor_pose,
    output wire [159:0] run_stats,
    input wire [2:0] enemy_kills,
    input wire [1:0] enemy_alive,
    input wire enemy_hit,enemy_charge,enemy_spawned,enemy_killed,
    output wire [31:0] tool_shot
);
    localparam IDLE=0,HR=1,HC=2,VR=3,VC=4,AR=5,AC=6,AW=7,DR=8,DC=9,SR=10,SC=11,RR=12,RC=13;
    localparam TITLE=0,PLAY=1,WIN=2,LOSE=3,PAUSE=4;
    reg [3:0] state;
    reg [3:0] left_time,right_time,use_time;
    reg jump_pending;
    reg interact_pending;
    reg signed [4:0] vy;
    reg gravity_div;
    reg [5:0] second_div;
    reg [5:0] refill_oxygen_grace;
    reg [1:0] supply_probe;
    reg [1:0] hremaining;
    reg [3:0] vremaining;
    reg hright,vdown;
    reg [3:0] probe;
    reg [4:0] brush;
    reg energy_spent;
    reg stroke_seen;
    reg [2:0] contact_col,contact_row;
    reg lava_contact,fire_contact,head_in_water;
    reg [3:0] damage_cooldown;
    reg [1:0] operation_aim;
    reg [2:0] operation_tool;
    reg [7:0] edit_data;
    reg signed [10:0] sx,sy;
    reg coord_valid;
    reg signed [4:0] planned_v;
    reg [2:0] death_cause;
    reg [12:0] elapsed_seconds;
    reg [7:0] deaths;
    reg [3:0] banked_fuel;
    reg [3:0] restart_window;
    reg restart_is_new;
    reg [8:0] drop_x;
    reg [7:0] drop_y;
    reg [3:0] drop_amount,notice_kind;
    reg relay_active;
    reg level_select,evac_active;
    reg [6:0] evac_seconds;
    reg [5:0] tools_used;
    reg [15:0] best_a,best_b;
    reg [2:0] dig_fx;
    reg [7:0] hit_col;
    reg [6:0] hit_row;
    reg hit_valid,head_sand;
    reg[2:0] hit_tool;
    reg[1:0] hit_aim;
    reg hit_facing;
    reg[8:0] safe_x,rescue_x;
    reg[7:0] safe_y,rescue_y;
    reg rescue_search,rescue_bad,rescue_locker;
    reg[1:0] rescue_phase;
    reg[2:0] rescue_col;
    reg[3:0] rescue_row,rescue_amount;
    wire rescue_hazard=!coord_valid || mem_q[3:0]==5 || mem_q[3:0]==7 ||
        (rescue_row>=1 && rescue_row<=7 && rescue_col>=1 &&
         (mem_q[3:0]==1 || mem_q[3:0]==2 || mem_q[3:0]==3 || mem_q[3:0]==6 || mem_q[3:0]==9));
    wire [17:0] gross=18'd1000+banked_fuel*18'd100+({10'd0,ore}<<1)+enemy_kills*18'd50;
    wire [17:0] penalty={5'd0,elapsed_seconds}+deaths*18'd100;
    wire [15:0] score=(gross>penalty)?gross-penalty:16'd0;
    wire [1:0] rank=(score>=1300)?2'd2:(score>=950)?2'd1:2'd0;
    wire [2:0] badges={elapsed_seconds<=480,deaths==0,tools_used==6'b111111};
    wire [6:0] lava_line=7'd103-(7'd90-evac_seconds)/7'd15;
    wire brush_checkpoint=(sx>=8 && sx<=32 && sy>=12 && sy<20) ||
                          (sx>=74 && sx<=85 && sy>=45 && sy<53);
    wire timeout_deadline=(state==IDLE && tick && !world_busy && second_div==29 && evac_active && evac_seconds<=1);
    reg [2:0] last_deposit,lost_cargo;
    wire [4:0] bank_room=5'd8-{1'b0,banked_fuel};
    wire [3:0] deposit_amount=({1'b0,fuel}<bank_room)?fuel:bank_room[3:0];
    wire [3:0] carry_room=4'd4-fuel;
    wire [3:0] recover_amount=(drop_amount<carry_room)?drop_amount:carry_room;
    wire [9:0] drop_dx=(px>drop_x)?{1'b0,px}-{1'b0,drop_x}:{1'b0,drop_x}-{1'b0,px};
    wire [8:0] drop_dy=(py>drop_y)?{1'b0,py}-{1'b0,drop_y}:{1'b0,drop_y}-{1'b0,py};
    wire [4:0] rescue_total={1'b0,drop_amount}+{1'b0,fuel};
    // Finite expedition budget: a careful bridge leaves room for extraction;
    // excessive water/structures require a real trip to a refill checkpoint.
    wire [6:0] operation_cost=(operation_tool==2 || operation_tool==5)?7'd8:
                              (operation_tool==3 || operation_tool==4)?7'd4:
                              (operation_tool==1)?7'd2:7'd1;
    wire base_location=(px<76 && py<50);
    wire locker_recovery=rescue_locker && base_location && drop_amount!=0 && fuel<4;
    wire relay_location=(px>=144 && px<=176 && py>=74 && py<=100);
    wire solid=(mem_q[3:0]==1 || mem_q[3:0]==2 || mem_q[3:0]==3 || mem_q[3:0]==6 || mem_q[3:0]==9);
    wire [7:0] key=(command>=8'h41 && command<=8'h5a)?command+8'd32:command;
    // A second physical R after terminal retry must not erase the retained
    // mission on TITLE. The title only accepts start or explicit double N.
    wire restart_key=command_valid && !rescue_search && ((key==8'h72 && mode!=TITLE) || key==8'h6e);
    wire restart_confirmed=(restart_window!=0 && restart_is_new==(key==8'h6e));
    wire restart_command=restart_key && (restart_confirmed || (key==8'h72 && (mode==LOSE || mode==WIN)));
    wire death_retry=restart_command && key==8'h72 && mode==LOSE;
    wire new_campaign=restart_command && !death_retry;
    wire pause_command=command_valid && key==8'h70 && mode==PLAY;
    wire contact_done=(state==DC && contact_col==6 && contact_row==7);
    wire lava_hit=lava_contact || (coord_valid && mem_q[3:0]==5);
    wire fire_hit=fire_contact || (coord_valid && mem_q[3:0]==7);
    wire creature_hit=enemy_hit && damage_cooldown==0 && !base_location && !(relay_active && relay_location);
    wire lethal_creature=creature_hit && health<=5;
    wire lethal_contact=contact_done && damage_cooldown==0 &&
                        ((lava_hit && health<=8) || (!lava_hit && fire_hit && health<=3));
    wire oxygen_deadline=(state==IDLE && tick && !world_busy && second_div==29 && refill_oxygen_grace==0 && oxygen<=(evac_active?2:1));
    wire lethal_submersion=contact_done && head_in_water && oxygen==1 && ticks[3:0]==0;
    // P cancels this action before damage; zero-health PAUSE is never committed.
    wire lose_now=(mode==PLAY) && !pause_command && (health==0 || oxygen==0 || oxygen_deadline || timeout_deadline || lethal_contact || lethal_submersion || lethal_creature);
    // Low word retains the v0.13 statistics ABI. High word is expedition state.
    assign run_stats={4'd0,enemy_alive,enemy_kills,rescue_locker,hit_facing,hit_tool,hit_aim,1'b0,lava_line,head_sand,hit_valid,hit_row,hit_col,
                      dig_fx,rank,badges,tools_used,score,(level_select?best_b:best_a),level_select,evac_seconds,evac_active,
                      lost_cargo,last_deposit,notice_kind,relay_active,drop_amount,drop_y,drop_x,
                      death_cause,elapsed_seconds,deaths,banked_fuel,3'd0,(restart_window!=0)};
    assign tool_shot={6'd0,py,px,operation_aim,operation_tool,facing,(energy_spent || energy!=0),energy_spent,stroke_seen};
    wire brush_in_player=(sx*2 < px+8 && sx*2+1>=px && sy*2 < py+14 && sy*2+1>=py);
    wire on_ladder;
    as_level_geometry level_geometry(.level(level_select),.px(px),.py(py),.x(10'd0),.y(10'd0),
        .on_ladder(on_ladder),.ladder_valid(),.ladder_color(),.gem_u(),.gem_v(),.backdrop_x());
    assign activity=(mode==PLAY)?{(use_time!=0 || dig_fx!=0),(left_time!=0 || right_time!=0)}:2'b00;
    assign actor_pose=(mode!=PLAY)?3'd0:activity[0]?3'd1:!grounded?(vy[4]?3'd2:3'd3):activity[1]?3'd4:3'd0;
    assign mem_we=(mode==PLAY && !lose_now && !pause_command && !restart_command && state==AW && coord_valid && !world_busy);
    assign mem_data=edit_data;
    always @* begin
        planned_v=vy;
        if(jump_pending && on_ladder) planned_v=-2;
        else if(jump_pending && grounded) planned_v=-4;
        else if(gravity_div==0 && vy<5) planned_v=vy+1'b1;
        sx=0; sy=0;
        case(state)
            HR,HC: begin
                sx=hright?$signed({2'd0,px})+8:$signed({2'd0,px})-1;
                sy=$signed({3'd0,py})+((probe==7)?13:(probe*2));
                sx=sx>>>1; sy=sy>>>1;
            end
            VR,VC: begin
                sx=$signed({2'd0,px})+((probe==4)?7:(probe*2));
                sy=vdown?$signed({3'd0,py})+14:$signed({3'd0,py})-1;
                sx=sx>>>1; sy=sy>>>1;
            end
            AR,AC,AW: begin
                if(operation_aim==0)begin
                    sx=($signed({2'd0,px})+(facing?8:-6))>>>1;
                    sy=($signed({3'd0,py})+((operation_tool==0)?11'sd0:11'sd6))>>>1;
                    sx=sx+($signed({6'd0,brush})%11'sd3);
                    sy=sy+($signed({6'd0,brush})/11'sd3);
                end else begin
                    sx=(($signed({2'd0,px})+4)>>>1)-1;
                    sy=(operation_aim==2)?(($signed({3'd0,py})+14)>>>1):(($signed({3'd0,py})>>>1)-4);
                    sx=sx+($signed({6'd0,brush})%11'sd3);
                    sy=sy+($signed({6'd0,brush})/11'sd3);
                end
            end
            RR,RC: begin
                sx=($signed({2'd0,rescue_x})-1+$signed({7'd0,rescue_col,1'b0}))>>>1;
                sy=($signed({3'd0,rescue_y})-2+$signed({6'd0,rescue_row,1'b0}))>>>1;
            end
            // Try the centre, then both foot edges. Partial overlap with the
            // real supply pad is sufficient; airborne/ordinary rock is not.
            SR,SC: begin sx=(px+((supply_probe==0)?4:(supply_probe==1)?0:7))>>1;sy=(py+14)>>1;end
            DR,DC:begin
                case(contact_col)
                    0:sx=$signed({2'd0,px})-1;
                    1:sx=$signed({2'd0,px});
                    2:sx=$signed({2'd0,px})+2;
                    3:sx=$signed({2'd0,px})+4;
                    4:sx=$signed({2'd0,px})+6;
                    5:sx=$signed({2'd0,px})+7;
                    default:sx=$signed({2'd0,px})+8;
                endcase
                sx=sx>>>1;sy=($signed({3'd0,py})+$signed({7'd0,contact_row,1'b0})-((contact_row==0 && (contact_col==0 || contact_col==6))?11'sd2:11'sd0))>>>1;
            end
            default: begin sx=(px+4)>>1; sy=(py+12)>>1; end
        endcase
        coord_valid=(sx>=0 && sx<`AS_WORLD_W && sy>=0 && sy<`AS_WORLD_H);
        mem_addr=coord_valid?(({7'd0,sy[7:0]}<<7)+({7'd0,sy[7:0]}<<5)+{7'd0,sx[7:0]}):15'd0;
    end
    task action_next;
        begin
            if(brush==11) state<=DR;
            else begin brush<=brush+1'b1; state<=AR; end
        end
    endtask
    task movement_done;
        begin
            probe<=0;brush<=0;energy_spent<=0;operation_aim<=aim;operation_tool<=tool;use_time<=0;
            stroke_seen<=use_time!=0 && energy!=0;
            contact_col<=0;contact_row<=0;lava_contact<=0;fire_contact<=0;head_in_water<=0;head_sand<=0;
            state<=(use_time!=0 && energy!=0)?AR:DR;
        end
    endtask
    always @(posedge clk) begin
        if(rst) begin
            state<=IDLE; busy<=0; restart_world<=0;
            px<=40; py<=18; facing<=1; oxygen<=100; energy<=100; health<=100;
            ore<=0; fuel<=0; tool<=0; mode<=TITLE; aim<=0; notice_ticks<=0;grounded<=0;
            vy<=0; gravity_div<=0; second_div<=0; ticks<=0;
            death_cause<=0;elapsed_seconds<=0;deaths<=0;banked_fuel<=0;restart_window<=0;restart_is_new<=0;
            drop_x<=0;drop_y<=0;drop_amount<=0;notice_kind<=0;relay_active<=0;last_deposit<=0;lost_cargo<=0;
            safe_x<=40;safe_y<=26;rescue_x<=40;rescue_y<=26;rescue_search<=0;rescue_bad<=0;
            rescue_locker<=0;rescue_phase<=0;rescue_col<=0;rescue_row<=0;rescue_amount<=0;hit_tool<=0;hit_aim<=0;hit_facing<=1;
            level_select<=0;evac_active<=0;evac_seconds<=90;tools_used<=0;best_a<=0;best_b<=0;dig_fx<=0;hit_col<=0;hit_row<=0;hit_valid<=0;
            left_time<=0; right_time<=0; use_time<=0; jump_pending<=0;interact_pending<=0;
            refill_oxygen_grace<=0;supply_probe<=0;
            hremaining<=0; vremaining<=0; hright<=1; vdown<=1; probe<=0;
            brush<=0; edit_data<=0; action_cycles<=0;energy_spent<=0;stroke_seen<=0;operation_aim<=0;operation_tool<=0;
            contact_col<=0;contact_row<=0;lava_contact<=0;fire_contact<=0;head_in_water<=0;head_sand<=0;damage_cooldown<=0;
        end else begin
            restart_world<=0;
            if(mode==WIN)begin
                if(level_select && score>best_b)best_b<=score;
                if(!level_select && score>best_a)best_a<=score;
            end
            if(tick && restart_window!=0)restart_window<=restart_window-1'b1;
            if(busy) action_cycles<=action_cycles+1'b1;
            // A terminal condition or pause cancels the entire in-flight action,
            // including a pending terrain write, before another substep executes.
            if(mode==PLAY && !lose_now && !pause_command && !restart_command) case(state)
                IDLE: if(tick && !world_busy && mode==PLAY) begin
                    busy<=1; action_cycles<=0; ticks<=ticks+1'b1;
                    if(notice_ticks!=0)notice_ticks<=notice_ticks-1'b1;
                    if(dig_fx!=0)dig_fx<=dig_fx-1'b1;else hit_valid<=0;
                    if(damage_cooldown!=0)damage_cooldown<=damage_cooldown-1'b1;
                    if(refill_oxygen_grace!=0)refill_oxygen_grace<=refill_oxygen_grace-1'b1;
                    if(left_time!=0) left_time<=left_time-1'b1;
                    if(right_time!=0) right_time<=right_time-1'b1;
                    if(second_div==29) begin
                        second_div<=0;
                        if(elapsed_seconds!=8191)elapsed_seconds<=elapsed_seconds+1'b1;
                        if(evac_active && evac_seconds!=0)evac_seconds<=evac_seconds-1'b1;
                        if(refill_oxygen_grace==0)begin
                            if(oxygen>(evac_active?2:1)) oxygen<=oxygen-(evac_active?7'd2:7'd1);
                            else oxygen<=0;
                        end
                    end else second_div<=second_div+1'b1;
                    if(jump_pending && grounded && !on_ladder)begin
                        gravity_div<=1'b1;
                        // Launch leaves the foothold even when the very first
                        // upward substep hits a low ceiling. Otherwise held W
                        // can restart a grounded jump forever over a lava gap.
                        grounded<=0;
                    end
                    else gravity_div<=~gravity_div;
                    vy<=planned_v; jump_pending<=0;
                    vremaining<=planned_v[4] ? -planned_v : planned_v;
                    vdown<=!planned_v[4]; probe<=0;
                    hremaining<=(left_time!=0 || right_time!=0)?((fuel==0)?2'd3:(fuel<=2 && ticks[0])?2'd3:2'd2):2'd0;
                    hright<=(right_time!=0);
                    if(left_time!=0 || right_time!=0) begin facing<=(right_time!=0); state<=HR; end
                    else if(planned_v!=0) state<=VR;
                    else movement_done;
                end
                HR: state<=HC;
                HC: if(!coord_valid || solid) begin
                    hremaining<=0; probe<=0;
                    if(vremaining!=0) state<=VR; else movement_done;
                end else if(probe!=7) begin probe<=probe+1'b1; state<=HR; end
                else begin
                    px<=hright?px+1'b1:px-1'b1; probe<=0;
                    if(hremaining>1) begin hremaining<=hremaining-1'b1; state<=HR; end
                    else if(vremaining!=0) state<=VR;
                    else movement_done;
                end
                VR: state<=VC;
                VC: if(!coord_valid || solid) begin
                    vy<=0; vremaining<=0;
                    if(vdown) grounded<=1;
                    movement_done;
                end else if(probe!=4) begin probe<=probe+1'b1; state<=VR; end
                else begin
                    py<=vdown?py+1'b1:py-1'b1; probe<=0; grounded<=0;
                    if(vremaining>1) begin vremaining<=vremaining-1'b1; state<=VR; end
                    else movement_done;
                end
                AR: state<=AC;
                AC: begin
                    if(coord_valid && operation_tool==2 && mem_q[3:0]==5 && (energy>=operation_cost || energy_spent))begin
                        edit_data<=8'he1;state<=AW; // Supported cooling bridge; no natural anchor.
                    end else if(coord_valid && operation_tool==3 && mem_q[3:0]==9 && (energy>=operation_cost || energy_spent))begin
                        edit_data<=8'hf7;state<=AW;
                    end else if(coord_valid && operation_tool==0 && mem_q[3:0]==2 && fuel>=4)begin
                        notice_ticks<=90;notice_kind<=1;action_next;
                    end else if(coord_valid && (energy>=operation_cost || energy_spent) && operation_tool==0 && (mem_q[3:0]==1 || mem_q[3:0]==2)) begin
                        edit_data<=0;
                        state<=AW;
                    end else if(coord_valid && (energy>=operation_cost || energy_spent) && operation_tool!=0 && mem_q[3:0]==0 && !brush_in_player && !brush_checkpoint) begin
                        edit_data<=(operation_tool==1)?8'd3:(operation_tool==2)?8'd4:(operation_tool==3)?8'hf7:(operation_tool==5)?8'd5:8'he1;
                        state<=AW;
                    end else action_next;
                end
                AW: begin
                    // Account only for a committed cell. A pause/restart may
                    // cancel AW, so charging in AC could grant unmined ore or
                    // spend energy for a cell that never reached RAM.
                    if(mem_we)begin
                        hit_tool<=operation_tool;hit_aim<=operation_aim;hit_facing<=facing;tools_used[operation_tool]<=1;dig_fx<=3;hit_valid<=1;hit_col<=sx[7:0];hit_row<=sy[6:0];
                        if(!energy_spent)begin energy<=energy-operation_cost;energy_spent<=1;end
                        if(operation_tool==0 && mem_q[3:0]==2)begin
                            if(ore!=255)ore<=ore+1'b1;
                            if(ore[1:0]==3 && fuel<4)fuel<=fuel+1'b1;
                        end
                    end
                    action_next;
                end
                DR: state<=DC;
                DC: begin
                    if(coord_valid && mem_q[3:0]==3 && contact_row==0)head_sand<=1;
                    if(coord_valid && mem_q[3:0]==5)lava_contact<=1;
                    if(coord_valid && mem_q[3:0]==7)fire_contact<=1;
                    if(coord_valid && mem_q[3:0]==4 && contact_row<=2 && contact_col>=1 && contact_col<=5)head_in_water<=1;
                    if(contact_col==6 && contact_row==7)begin
                        if(damage_cooldown==0 && (lava_contact || (coord_valid && mem_q[3:0]==5)))begin
                            health<=(health>8)?health-8:0;damage_cooldown<=6;
                        end else if(damage_cooldown==0 && (fire_contact || (coord_valid && mem_q[3:0]==7)))begin
                            health<=(health>3)?health-3:0;damage_cooldown<=6;
                        end
                        if(head_in_water && oxygen!=0 && ticks[3:0]==0)oxygen<=oxygen-1'b1;
                        if(grounded && !lava_hit && !fire_hit && !head_in_water)begin safe_x<=px;safe_y<=py;end
                        if(drop_amount!=0 && !rescue_locker && fuel<4 && drop_dx<=10 && drop_dy<=16)begin
                            fuel<=fuel+recover_amount;drop_amount<=drop_amount-recover_amount;
                            notice_ticks<=90;notice_kind<=7;
                        end
                        if(interact_pending)begin supply_probe<=0;state<=SR;end
                        else begin busy<=0;state<=IDLE;end
                    end else begin
                        if(contact_col==6)begin contact_col<=0;contact_row<=contact_row+1'b1;end
                        else contact_col<=contact_col+1'b1;
                        state<=DR;
                    end
                end
                SR:state<=SC;
                SC:begin
                    if(mode==PLAY && (base_location || relay_location) &&
                       !(coord_valid && mem_q[3:0]==6) && supply_probe<2)begin
                        supply_probe<=supply_probe+1'b1;state<=SR;
                    end else begin
                    interact_pending<=0;
                    if(mode==PLAY)begin
                        if((base_location || (relay_location && banked_fuel>=2)) && coord_valid && mem_q[3:0]==6)begin
                            oxygen<=100;energy<=100;health<=100;
                            // This grace is independent of mission time. E
                            // cannot postpone the evacuation countdown.
                            refill_oxygen_grace<=30;
                            if(rescue_locker && base_location && drop_amount!=0 && fuel<4)begin
                                fuel<=fuel+recover_amount;drop_amount<=drop_amount-recover_amount;
                                rescue_locker<=(drop_amount>recover_amount);last_deposit<=0;
                            end else begin
                                banked_fuel<=banked_fuel+deposit_amount;
                                fuel<=fuel-deposit_amount;last_deposit<=deposit_amount[2:0];
                            end
                            notice_ticks<=90;notice_kind<=(deposit_amount!=0)?4'd2:4'd11;
                            if(relay_location)begin relay_active<=1;notice_kind<=6;end
                            if(!locker_recovery && deposit_amount!=0 && banked_fuel+deposit_amount>=8)begin notice_kind<=5;if(!evac_active)begin evac_active<=1;evac_seconds<=90;second_div<=0;end end
                            else if(!locker_recovery && banked_fuel<4 && banked_fuel+deposit_amount>=4)notice_kind<=4;
                            else if(!locker_recovery && banked_fuel<2 && banked_fuel+deposit_amount>=2)notice_kind<=3;
                            if(rescue_locker && base_location && drop_amount!=0 && fuel<4)notice_kind<=7;
                            damage_cooldown<=0;
                        end else if(relay_location && banked_fuel<2)begin
                            notice_ticks<=90;notice_kind<=10;
                        end else if(px>=252 && py>=172)begin
                            if(banked_fuel>=8)begin mode<=WIN;notice_ticks<=0;end
                            else begin notice_ticks<=90;notice_kind<=9;end
                        end else begin
                            notice_ticks<=90;
                            notice_kind<=(base_location || relay_location)?4'd12:4'd13;
                        end
                    end
                    busy<=0;state<=IDLE;
                    end
                end
                default: begin state<=IDLE; busy<=0; end
            endcase
            // New input wins over countdowns when a byte and a tick coincide.
            if(mode==PLAY && !pause_command && !lose_now && !restart_command)begin
                if(creature_hit)begin health<=health-7'd5;damage_cooldown<=6;end
                if(enemy_charge && energy!=0)begin energy<=energy-1'b1;tools_used[0]<=1;dig_fx<=3;end
                if(enemy_spawned)begin notice_ticks<=90;notice_kind<=14;end
                if(enemy_killed)begin notice_ticks<=90;notice_kind<=15;end
            end
            if(command_valid) begin
                case(key)
                    8'h61: if(mode==PLAY && !lose_now)begin left_time<=2; right_time<=0; end
                    8'h64: if(mode==PLAY && !lose_now)begin right_time<=2; left_time<=0; end
                    8'h78: begin left_time<=0; right_time<=0; end
                    8'h77,8'h20: if(mode==PLAY && !lose_now)jump_pending<=1;
                    8'h6a: if(mode==PLAY && !lose_now && use_time==0)use_time<=1;
                    8'h6c: if(mode==TITLE && banked_fuel==0 && ore==0 && deaths==0)begin level_select<=!level_select;restart_world<=1;end
                    8'h31: if(mode==PLAY && !lose_now)tool<=0;
                    8'h32: if(mode==PLAY && !lose_now)tool<=1;
                    8'h33: if(mode==PLAY && !lose_now)tool<=2;
                    8'h34: if(mode==PLAY && !lose_now)tool<=3;
                    8'h35: if(mode==PLAY && !lose_now)tool<=4;
                    8'h36: if(mode==PLAY && !lose_now)begin
                        if(banked_fuel>=4)tool<=5;
                        else begin notice_ticks<=90;notice_kind<=8;end
                    end
                    8'h69:if(mode==PLAY && !lose_now)aim<=1;
                    8'h6b:if(mode==PLAY && !lose_now)aim<=2;
                    8'h66:if(mode==PLAY && !lose_now)aim<=0;
                    8'h70: if(mode==PLAY) mode<=PAUSE; else if(mode==PAUSE) mode<=PLAY;
                    8'h0d,8'h0a,8'h65: begin
                        if(mode==TITLE)begin mode<=PLAY;restart_window<=0;end
                        else if(mode==PLAY)interact_pending<=1;
                    end
                    8'h72,8'h6e: if(restart_command)begin
                        state<=IDLE; busy<=0; restart_world<=new_campaign;
                        px<=(death_retry && relay_active)?9'd156:9'd40;
                        py<=(death_retry && relay_active)?8'd92:8'd18;
                        facing<=1; oxygen<=100; energy<=100; health<=100;
                        if(new_campaign)ore<=0;
                        fuel<=0; mode<=TITLE; aim<=0;notice_ticks<=0;notice_kind<=0;grounded<=0; vy<=0;tool<=0;
                        death_cause<=0;restart_window<=0;dig_fx<=0;hit_valid<=0;hit_tool<=0;hit_aim<=0;hit_facing<=1;rescue_search<=0;
                        safe_x<=(death_retry && relay_active)?9'd156:9'd40;safe_y<=(death_retry && relay_active)?8'd92:8'd26;
                        if(death_retry && evac_active)evac_seconds<=90;
                        if(new_campaign)begin
                            elapsed_seconds<=0;deaths<=0;banked_fuel<=0;evac_active<=0;evac_seconds<=90;tools_used<=0;
                            relay_active<=0;drop_amount<=0;drop_x<=0;drop_y<=0;rescue_locker<=0;last_deposit<=0;lost_cargo<=0;
                        end
                        left_time<=0; right_time<=0; use_time<=0; jump_pending<=0;interact_pending<=0;
                        second_div<=0; gravity_div<=0; ticks<=0;
                        refill_oxygen_grace<=0;supply_probe<=0;
                        contact_col<=0;contact_row<=0;lava_contact<=0;fire_contact<=0;head_in_water<=0;head_sand<=0;damage_cooldown<=0;
                    end else if(restart_key)begin restart_window<=15;restart_is_new<=(key==8'h6e);end
                endcase
            end
            // Discard buffered gameplay input outside PLAY; no stale movement replays.
            if((mode!=PLAY && !rescue_search) || pause_command || lose_now)begin
                state<=IDLE;busy<=0;
                left_time<=0;right_time<=0;use_time<=0;
                jump_pending<=0;interact_pending<=0;
                hremaining<=0;vremaining<=0;
                stroke_seen<=0;
            end
            // Bounded read-only safety scan after death. Keep salvage near the
            // last real foothold, and fall back only if that space has changed.
            if(rescue_search && mode==LOSE)begin
                if(state==RR)state<=RC;
                else if(state==RC)begin
                    if(rescue_hazard)rescue_bad<=1;
                    if(rescue_col==4 && rescue_row==8)begin
                        if((rescue_bad || rescue_hazard) && rescue_phase<2)begin
                            rescue_phase<=rescue_phase+1'b1;
                            rescue_x<=(rescue_phase==0 && relay_active)?9'd156:9'd40;
                            rescue_y<=(rescue_phase==0 && relay_active)?8'd92:8'd26;
                            rescue_col<=0;rescue_row<=0;rescue_bad<=0;state<=RR;
                        end else begin
                            // If all three candidate spaces were flooded, the
                            // fuel is held in the base locker, not a lava cell.
                            rescue_locker<=rescue_bad || rescue_hazard;
                            drop_x<=(rescue_bad || rescue_hazard)?9'd40:rescue_x;
                            drop_y<=(rescue_bad || rescue_hazard)?8'd26:rescue_y;
                            drop_amount<=rescue_amount;rescue_search<=0;busy<=0;state<=IDLE;
                        end
                    end else begin
                        if(rescue_col==4)begin rescue_col<=0;rescue_row<=rescue_row+1'b1;end
                        else rescue_col<=rescue_col+1'b1;
                        state<=RR;
                    end
                end
            end
            // lose_now already gives pause priority before committing damage.
            // Retry restores only the player; full restart resets the mission.
            if(lose_now && !restart_command)begin
                mode<=LOSE;
                death_cause<=timeout_deadline?3'd5:lethal_creature?3'd6:lethal_contact?(lava_hit?3'd1:3'd2):lethal_submersion?3'd4:3'd3;
                if(deaths!=255)deaths<=deaths+1'b1;
                lost_cargo<=fuel[2:0];fuel<=0;
                if(fuel!=0)begin
                    rescue_amount<=(rescue_total>8)?4'd8:rescue_total[3:0];
                    rescue_x<=safe_x;rescue_y<=safe_y;rescue_phase<=0;rescue_col<=0;rescue_row<=0;
                    rescue_bad<=0;rescue_search<=1;state<=RR;busy<=1;
                end
                if(timeout_deadline)evac_seconds<=0;
                if((oxygen_deadline || timeout_deadline) && elapsed_seconds!=8191)elapsed_seconds<=elapsed_seconds+1'b1;
                if(health==0 || lethal_contact || lethal_creature)begin health<=0;damage_cooldown<=6;end
                if(oxygen==0 || oxygen_deadline || lethal_submersion)oxygen<=0;
            end
        end
    end
endmodule
`default_nettype wire
