`default_nettype none
// Verification adapter only. Every game/material update is production RTL.
// Exposes read-only observation; control is ASCII commands plus logical ticks.
module as_play_top(
 input wire clk,rst,tick,command_valid,input wire[7:0] command,
 input wire world_step,vblank,input wire[14:0] display_addr,
 output wire[7:0] display_q,py,ore,output wire[8:0] px,
 output wire[6:0] oxygen,energy,health,notice,output wire[3:0] fuel,
 output wire[2:0] tool,mode,pose,output wire[1:0] aim,activity,
 output wire grounded,facing,game_busy,world_busy,initialized,restart,
 output wire[31:0] ticks,commits,physics_cycles,output wire[15:0] action_cycles,
 output wire[159:0] stats,output wire[63:0] enemies
);
 wire[14:0] addr;wire[7:0] q,data;wire we,front;
 as_turn game(clk,rst,tick,world_busy,command_valid,command,addr,q,we,data,
  game_busy,restart,px,py,facing,oxygen,energy,health,ore,fuel,tool,mode,aim,
  notice,grounded,ticks,action_cycles,activity,pose,stats,enemies);
 as_world world(clk,rst,restart,vblank,world_step,display_addr,display_q,addr,q,
  we,data,world_busy,initialized,front,commits,physics_cycles,stats[72],stats[64],stats[142:136]);
endmodule
`default_nettype wire
