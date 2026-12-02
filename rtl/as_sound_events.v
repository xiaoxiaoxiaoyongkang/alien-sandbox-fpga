`default_nettype none
// Observe committed game state, not key presses or speculative brush reads.
module as_sound_events(
 input wire clk,rst,command_valid,input wire[7:0] command,
 input wire[2:0] mode,input wire[8:0] px,input wire[7:0] py,
 input wire grounded,input wire[6:0] health,oxygen,input wire[3:0] fuel,
 input wire[159:0] run_stats,input wire mem_we,input wire[7:0] mem_q,mem_data,
 output reg[3:0] event_id,output reg muted
);
 reg[2:0] previous_mode;
 reg[6:0] previous_hp,previous_oxygen;
 reg[3:0] previous_fuel,previous_bank,previous_notice;
 reg[7:0] previous_y;
 reg previous_ground,previous_relay,previous_evac,previous_sand;reg[31:0] previous_ticks;
 wire[3:0] bank=run_stats[7:4],notice=run_stats[57:54];
 always @(posedge clk)begin
  if(rst)begin
   event_id<=0;muted<=0;previous_mode<=0;previous_hp<=100;previous_oxygen<=100;
   previous_fuel<=0;previous_bank<=0;previous_notice<=0;previous_y<=18;
   previous_ground<=0;previous_relay<=0;previous_evac<=0;previous_sand<=0;previous_ticks<=0;
  end else begin
   event_id<=0;
   if(command_valid && (command==8'h6d || command==8'h4d))muted<=!muted;
   if(mode==3 && previous_mode!=3)event_id<=9;
   else if(mode==2 && previous_mode!=2)event_id<=10;
   else if(mode==1)begin
    if(health<previous_hp)event_id<=7;
    else if(run_stats[64] && !previous_evac)event_id<=12;
    else if(run_stats[135] && !previous_sand)event_id<=14;
    else if(oxygen<=20 && run_stats[28:16]!=previous_ticks && run_stats[28:16]%2==0)event_id<=15;
    else if(bank>previous_bank)begin
     if((previous_bank<2 && bank>=2)||(previous_bank<4 && bank>=4)||(previous_bank<8 && bank>=8))event_id<=6;
     else event_id<=5;
    end else if(run_stats[53] && !previous_relay)event_id<=13;
    else if(oxygen<=20 && previous_oxygen>20)event_id<=8;
    else if(fuel>previous_fuel)event_id<=4;
    else if(previous_mode==0)event_id<=1;
    else if(py<previous_y && previous_ground && !grounded)event_id<=2;
    else if(notice!=previous_notice && (notice==1 || notice==8 || notice==9 || notice==10))event_id<=11;
    else if(mem_we && mem_data==0 && (mem_q[3:0]==1 || mem_q[3:0]==2))event_id<=3;
   end
   previous_mode<=mode;previous_hp<=health;previous_oxygen<=oxygen;
   previous_fuel<=fuel;previous_bank<=bank;previous_notice<=notice;
   previous_evac<=run_stats[64];previous_sand<=run_stats[135];previous_ticks<={19'd0,run_stats[28:16]};
   previous_y<=py;previous_ground<=grounded;previous_relay<=run_stats[53];
  end
 end
endmodule
`default_nettype wire
