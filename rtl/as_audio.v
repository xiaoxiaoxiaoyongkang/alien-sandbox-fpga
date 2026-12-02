`default_nettype none
// Single-clock, single-voice passive-buzzer sequencer. Events are one-clock
// pulses; higher-priority effects preempt, repeated low-priority edits coalesce.
module as_audio #(parameter integer CLOCK_HZ=25200000)(
 input wire clk,rst,mute,paused,input wire[3:0] event_id,
 output reg buzzer,output reg active
);
 localparam integer MS_TICKS=(CLOCK_HZ/1000<1)?1:CLOCK_HZ/1000;
 reg[15:0] millisecond;
 reg[17:0] phase_count;
 reg[10:0] remaining;
 reg[3:0] effect;
 reg[2:0] step;
 function[2:0] priority_of(input[3:0] id);begin
  case(id)9,10:priority_of=7;12:priority_of=6;14,15:priority_of=4;7:priority_of=6;5,6,13:priority_of=5;
   8:priority_of=4;4:priority_of=3;1,2,11:priority_of=2;3:priority_of=1;
   default:priority_of=0;endcase
 end endfunction
 // {last, duration_ms, tone}; tone zero is a silent rest.
 function[16:0] note(input[3:0] id,input[2:0] n);begin
  note={1'b1,11'd1,5'd0};
  case(id)
   1:case(n)0:note={1'b0,11'd60,5'd7};1:note={1'b0,11'd90,5'd8};default:note={1'b1,11'd120,5'd10};endcase
   2:if(n==0)note={1'b0,11'd30,5'd4};else note={1'b1,11'd45,5'd5};
   3:if(n==0)note={1'b0,11'd12,5'd13};else note={1'b1,11'd10,5'd14};
   4:if(n==0)note={1'b0,11'd60,5'd9};else note={1'b1,11'd100,5'd12};
   5:case(n)0:note={1'b0,11'd50,5'd8};1:note={1'b0,11'd50,5'd9};default:note={1'b1,11'd150,5'd10};endcase
   6:case(n)0:note={1'b0,11'd60,5'd8};1:note={1'b0,11'd60,5'd9};2:note={1'b0,11'd60,5'd10};default:note={1'b1,11'd200,5'd11};endcase
   7:if(n==0)note={1'b0,11'd100,5'd2};else note={1'b1,11'd100,5'd16};
   8:case(n)0:note={1'b0,11'd80,5'd15};1:note={1'b0,11'd80,5'd0};default:note={1'b1,11'd80,5'd15};endcase
   9:case(n)0:note={1'b0,11'd150,5'd3};1:note={1'b0,11'd150,5'd2};default:note={1'b1,11'd280,5'd1};endcase
   10:case(n)0:note={1'b0,11'd100,5'd7};1:note={1'b0,11'd100,5'd15};2:note={1'b0,11'd100,5'd5};default:note={1'b1,11'd280,5'd10};endcase
   11:note={1'b1,11'd45,5'd16};
   12:case(n)0:note={1'b0,11'd180,5'd4};1:note={1'b0,11'd180,5'd5};2:note={1'b0,11'd180,5'd4};default:note={1'b1,11'd180,5'd5};endcase
   14:if(n==0)note={1'b0,11'd25,5'd13};else note={1'b1,11'd40,5'd16};
   15:case(n)0:note={1'b0,11'd65,5'd1};1:note={1'b0,11'd85,5'd0};default:note={1'b1,11'd65,5'd1};endcase
   13:if(n==0)note={1'b0,11'd50,5'd10};else note={1'b1,11'd90,5'd11};
   default:begin end
  endcase
 end endfunction
 function[17:0] half_period(input[4:0] tone);begin
  case(tone)
   1:half_period=CLOCK_HZ/(2*262);2:half_period=CLOCK_HZ/(2*330);
   3:half_period=CLOCK_HZ/(2*392);4:half_period=CLOCK_HZ/(2*880);
   5:half_period=CLOCK_HZ/(2*1175);7:half_period=CLOCK_HZ/(2*784);
   8:half_period=CLOCK_HZ/(2*1046);9:half_period=CLOCK_HZ/(2*1319);
   10:half_period=CLOCK_HZ/(2*1568);11:half_period=CLOCK_HZ/(2*2093);
   12:half_period=CLOCK_HZ/(2*1760);13:half_period=CLOCK_HZ/(2*1850);
   14:half_period=CLOCK_HZ/(2*2200);15:half_period=CLOCK_HZ/(2*988);
   16:half_period=CLOCK_HZ/(2*220);default:half_period=1;
  endcase
 end endfunction
 wire[16:0] current_note=note(effect,step),next_note=note(effect,step+1'b1),first_note=note(event_id,0);
 wire[17:0] divider=half_period(current_note[4:0]);
 always @(posedge clk)begin
  if(rst || mute || paused)begin
   buzzer<=0;active<=0;millisecond<=0;phase_count<=0;remaining<=0;effect<=0;step<=0;
  end else if(priority_of(event_id)!=0 && (!active || priority_of(event_id)>priority_of(effect)))begin
   active<=1;effect<=event_id;step<=0;remaining<=first_note[15:5];
   millisecond<=0;phase_count<=0;buzzer<=0;
  end else if(active)begin
   if(current_note[4:0]==0)begin buzzer<=0;phase_count<=0;end
   else if(phase_count>=divider-1'b1)begin phase_count<=0;buzzer<=!buzzer;end
   else phase_count<=phase_count+1'b1;
   if(millisecond==MS_TICKS-1)begin
    millisecond<=0;
    if(remaining>1)remaining<=remaining-1'b1;
    else begin
     buzzer<=0;phase_count<=0;
     if(current_note[16])begin active<=0;effect<=0;remaining<=0;end
     else begin step<=step+1'b1;remaining<=next_note[15:5];end
    end
   end else millisecond<=millisecond+1'b1;
  end else begin buzzer<=0;millisecond<=0;phase_count<=0;end
 end
endmodule
`default_nettype wire
