`default_nettype none
// Small procedural markers, no new framebuffer or texture ROM. Caller draws
// them before the actor so a marker never paints over the astronaut.
module as_mission_markers(
 input wire[9:0] x,y,input wire[3:0] bank,input wire relay_active,
 input wire[8:0] drop_x,input wire[7:0] drop_y,input wire[3:0] drop_amount,
 input wire[31:0] ticks,output reg valid,output reg[6:0] color
);
 wire[10:0] raw_x={1'b0,drop_x,1'b0}+11'd8;
 wire[9:0] raw_y={1'b0,drop_y,1'b0}+10'd44;
 wire[9:0] cx=(raw_x<6)?10'd6:(raw_x>633)?10'd633:raw_x[9:0];
 wire[9:0] top=(raw_y<46)?10'd46:(raw_y>430)?10'd430:raw_y;
 always @*begin
  valid=0;color=0;
  if(x>=314 && x<326 && y>=214 && y<226)begin
   valid=1;color=(bank<2)?7'd108:relay_active?7'd30:7'd123;
   if(bank>=2 && ((x>=319 && x<=320)||(y>=219 && y<=220)))color=127;
  end
  if(x>=319 && x<=320 && y>=226 && y<242)begin valid=1;color=110;end
  if(x>=308 && x<333 && y>=242 && y<244)begin valid=1;color=110;end
  if(drop_amount!=0 && x>=cx-5 && x<=cx+5 && y>=top && y<top+14)begin
   if(y>=top+3)begin
    valid=1;color=(x==cx-5 || x==cx+5 || y==top+3 || y==top+13)?(ticks[3]?7'd127:7'd126):7'd119;
    if(x==cx && y>=top+6 && y<=top+10)color=126;
   end else if(x>=cx-2 && x<=cx+2)begin valid=1;color=127;end
  end
 end
endmodule
`default_nettype wire
