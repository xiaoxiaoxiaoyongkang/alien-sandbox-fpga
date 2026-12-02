`default_nettype none
// One bounded game turn: player edits/contact, then read-only creature AI.
// The world CA starts only after both have completed, sharing the real RAM.
module as_turn(
 input wire clk,rst,tick,world_busy,command_valid,input wire[7:0] command,
 output wire[14:0] mem_addr,input wire[7:0] mem_q,output wire mem_we,output wire[7:0] mem_data,
 output wire busy,restart_world,output wire[8:0] px,output wire[7:0] py,output wire facing,
 output wire[6:0] oxygen,energy,health,output wire[7:0] ore,output wire[3:0] fuel,
 output wire[2:0] tool,mode,output wire[1:0] aim,output wire[6:0] notice_ticks,
 output wire grounded,output wire[31:0] ticks,output reg[15:0] action_cycles,
 output wire[1:0] activity,output wire[2:0] actor_pose,output wire[159:0] run_stats,
 output wire[63:0] enemies
);
 wire player_busy,enemy_busy,enemy_done;wire[14:0] player_addr,enemy_addr;
 wire player_we,hero_hit,charge,spawned,killed;wire[7:0] player_data;
 wire[2:0] kills;wire[1:0] alive;wire[31:0] shot;
 reg[31:0] shot_hold;reg[1:0] phase;reg was_player_busy,enemy_start;
 wire[15:0] player_cycles,enemy_cycles;
 wire pause_now=command_valid && (command==8'h70 || command==8'h50) && mode==1;
 wire enemy_enable=mode==1 && !pause_now && !restart_world;
 assign mem_addr=enemy_busy?enemy_addr:player_addr;
 assign mem_we=player_we && !enemy_busy && phase!=2;
 assign mem_data=player_data;
 assign busy=player_busy || phase!=0 || enemy_busy;
 as_game player(.clk(clk),.rst(rst),.tick(tick && phase==0),.world_busy(world_busy || enemy_busy || phase==2),
  .command_valid(command_valid),.command(command),.mem_addr(player_addr),.mem_q(mem_q),.mem_we(player_we),.mem_data(player_data),
  .busy(player_busy),.restart_world(restart_world),.px(px),.py(py),.facing(facing),.oxygen(oxygen),.energy(energy),.health(health),
  .ore(ore),.fuel(fuel),.tool(tool),.mode(mode),.aim(aim),.notice_ticks(notice_ticks),.grounded(grounded),.ticks(ticks),
  .action_cycles(player_cycles),.activity(activity),.actor_pose(actor_pose),.run_stats(run_stats),
  .enemy_kills(kills),.enemy_alive(alive),.enemy_hit(hero_hit),.enemy_charge(charge),.enemy_spawned(spawned),.enemy_killed(killed),.tool_shot(shot));
 as_enemies creatures(clk,rst,restart_world,enemy_start,enemy_enable,run_stats[72],run_stats[7:4],px,py,shot_hold,
  enemy_addr,mem_q,enemy_busy,enemy_done,hero_hit,charge,spawned,killed,alive,kills,enemies,enemy_cycles);
 always @(posedge clk)begin
  if(rst || restart_world)begin phase<=0;was_player_busy<=0;enemy_start<=0;shot_hold<=0;action_cycles<=0;end
  else begin
   enemy_start<=0;was_player_busy<=player_busy;
   if(phase!=0)begin if(action_cycles!=65535)action_cycles<=action_cycles+1'b1;end
   if(mode!=1 || pause_now)phase<=0;
   else case(phase)
    0:if(tick && !world_busy && !enemy_busy)begin phase<=1;action_cycles<=0;end
    1:if(was_player_busy && !player_busy)begin shot_hold<=shot;enemy_start<=1;phase<=2;end
    2:if(enemy_done)phase<=0;
    default:phase<=0;
   endcase
  end
 end
endmodule
`default_nettype wire
