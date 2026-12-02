`default_nettype none
`include "as_config.vh"
module as_core(
    input wire clk,rst,
    input wire command_valid,
    input wire [7:0] command,
    output wire [11:0] rgb,
    output wire hs,vs,de,
    output wire [31:0] physics_commits,
    output wire [31:0] physics_cycles,
    output wire buzzer
);
    wire [9:0] x,y;
    wire raw_de,raw_hs,raw_vs,vblank,frame_start;
    as_video_timing timing(clk,rst,x,y,raw_de,raw_hs,raw_vs,vblank,frame_start);
    wire [14:0] display_addr,host_addr;
    wire [7:0] display_q,host_q,host_data;
    wire world_busy,initialized,front,host_we,game_busy,restart_world;
    wire [8:0] px;
    wire [7:0] py,ore;
    wire facing,grounded;
    wire [6:0] oxygen,energy,health;
    wire [3:0] fuel;
    wire [2:0] tool,mode;
    wire [1:0] aim;
    wire [6:0] notice_ticks;
    wire [1:0] activity;
    wire [2:0] actor_pose;
    wire [159:0] run_stats;
    wire [63:0] enemies;
    wire [3:0] sound_event;wire muted,audio_active;
    as_sound_events sounds(clk,rst,command_valid,command,mode,px,py,grounded,health,oxygen,fuel,
        run_stats,host_we,host_q,host_data,sound_event,muted);
    as_audio audio(clk,rst,muted,(mode==0 || mode==4 || !initialized),sound_event,buzzer,audio_active);
    wire [3:0] cached_type,cached_neighbours,cached_ore;
    wire cache_ready;
    wire [31:0] ticks;
    wire [15:0] action_cycles;
    reg half,pending,game_tick,world_step,game_busy_d;
    reg restart_pending,safe_restart;
    reg restart_measuring,restart_budget_exceeded;
    reg [15:0] restart_cycles,max_restart_cycles;
    (* keep="true" *) reg[31:0] max_physics_cycles;
    (* keep="true" *) reg[15:0] max_action_cycles;
    reg runtime_budget_exceeded;
    always @(posedge clk)begin
        if(rst)begin max_physics_cycles<=0;max_action_cycles<=0;runtime_budget_exceeded<=0;end
        else begin
            if(physics_cycles>max_physics_cycles)max_physics_cycles<=physics_cycles;
            if(game_busy_d && !game_busy && action_cycles>max_action_cycles)max_action_cycles<=action_cycles;
            if(physics_cycles>420000 || (game_busy && action_cycles>=1600))runtime_budget_exceeded<=1;
        end
    end
    // Detect a restart that consumes the 36000-cycle blanking window. The
    // sticky flag reaches the HUD, so implementation retains the detector.
    always @(posedge clk)begin
        if(rst)begin restart_measuring<=0;restart_budget_exceeded<=0;restart_cycles<=0;max_restart_cycles<=0;end
        else if(safe_restart)begin restart_measuring<=1;restart_cycles<=0;end
        else if(restart_measuring)begin
            if(restart_cycles!=65535)restart_cycles<=restart_cycles+1'b1;
            if(restart_cycles>=36000)restart_budget_exceeded<=1;
            if(initialized && cache_ready)begin
                restart_measuring<=0;
                if(restart_cycles>max_restart_cycles)max_restart_cycles<=restart_cycles;
            end
        end
    end
    // A new game must not overwrite the displayed bank during active video.
    // 2*AS_WORLD_N initialization cycles fit into the 36000-cycle vertical blank.
    always @(posedge clk) begin
        if(rst) begin restart_pending<=0;safe_restart<=0;end
        else begin
            safe_restart<=0;
            if(restart_world) restart_pending<=1;
            if(vblank && (restart_pending || restart_world))begin safe_restart<=1;restart_pending<=0;end
        end
    end
    as_world world(clk,rst,safe_restart,vblank,world_step,display_addr,display_q,
        host_addr,host_q,host_we,host_data,world_busy,initialized,front,physics_commits,physics_cycles,run_stats[72],run_stats[64],run_stats[142:136]);
    as_turn game(clk,rst,game_tick,world_busy,command_valid,command,host_addr,host_q,
        host_we,host_data,game_busy,restart_world,px,py,facing,oxygen,energy,health,ore,
        fuel,tool,mode,aim,notice_ticks,grounded,ticks,action_cycles,activity,actor_pose,run_stats,enemies);
    as_scene_cache scene_cache(clk,rst,x,y,initialized,front,game_busy,display_addr,display_q,
        cached_type,cached_neighbours,cached_ore,cache_ready);
    always @(posedge clk) begin
        if(rst || safe_restart) begin
            half<=0;pending<=0;game_tick<=0;world_step<=0;game_busy_d<=0;
        end else begin
            game_tick<=0;world_step<=0;game_busy_d<=game_busy;
            if(restart_pending || restart_world) pending<=0;
            else begin
                if(vblank) begin half<=~half;if(half && initialized) pending<=1;end
                if(pending && !world_busy && !game_busy) begin game_tick<=1;pending<=0;end
                if(game_busy_d && !game_busy && mode==1) world_step<=1;
            end
        end
    end
    // Snapshot UI and actor state at the frame boundary to prevent tearing.
    reg [8:0] draw_px;
    reg [7:0] draw_py,draw_ore;
    reg draw_facing,draw_ready;
    reg [6:0] draw_o2,draw_energy,draw_hp;
    reg [3:0] draw_fuel;
    reg [2:0] draw_tool,draw_mode;
    reg [1:0] draw_aim;
    reg [31:0] draw_ticks;
    reg [159:0] draw_stats;
    reg [63:0] draw_enemies;
    reg [6:0] draw_notice;
    reg [1:0] draw_activity;
    reg [2:0] draw_pose;
    always @(posedge clk) begin
        if(rst) begin
            draw_px<=40;draw_py<=18;draw_ore<=0;draw_facing<=1;draw_ready<=0;
            draw_o2<=100;draw_energy<=100;draw_hp<=100;draw_fuel<=0;
            draw_tool<=0;draw_mode<=0;draw_ticks<=0;draw_aim<=0;draw_notice<=0;draw_activity<=0;draw_pose<=0;
            draw_stats<=0;draw_enemies<=0;
        end else if(frame_start) begin
            draw_px<=px;draw_py<=py;draw_ore<=ore;draw_facing<=facing;draw_ready<=initialized && cache_ready;
            draw_o2<=oxygen;draw_energy<=energy;draw_hp<=health;draw_fuel<=fuel;
            draw_tool<=tool;draw_mode<=mode;draw_ticks<=ticks;draw_aim<=aim;
            draw_notice<=notice_ticks;
            draw_activity<=activity;
            draw_pose<=actor_pose;
            draw_enemies<=enemies;
            draw_stats<=run_stats|{157'd0,muted,(restart_budget_exceeded || runtime_budget_exceeded),1'b0};
        end
    end
    as_renderer renderer(clk,rst,x,y,raw_de,raw_hs,raw_vs,draw_ready,cached_type,cached_neighbours,cached_ore,
        draw_px,draw_py,draw_facing,draw_o2,draw_energy,draw_hp,draw_ore,draw_fuel,
        draw_tool,draw_mode,draw_aim,draw_notice,draw_pose,draw_ticks,rgb,hs,vs,de,draw_stats,draw_enemies);
endmodule
`default_nettype wire
