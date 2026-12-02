`default_nettype none
// One bounded span for every HUD/panel string. Check full offsets before
// truncating the font row to three bits; never repeat an eight-row glyph.
(* use_dsp="no" *) module as_text_layout(
 input wire[9:0] x,y,left,top,input wire[4:0] columns,
 input wire large_text,input wire[127:0] message,
 output reg[6:0] ch,output reg[2:0] row,col,
 output reg valid,sub_x,sub_y
);
 reg[9:0] dx,dy,row_full,position,glyph_offset;
 always @*begin
  dx=x-left;dy=y-top;row_full=0;position=0;glyph_offset=0;
  ch=32;row=0;col=0;valid=0;sub_x=0;sub_y=0;
  if(large_text)begin
   row_full=dy/10'd3;position=dx/10'd18;glyph_offset=dx%10'd18;
   col=glyph_offset/10'd3;sub_x=(dx%10'd3)!=0;sub_y=(dy%10'd3)!=0;
  end else begin
   row_full=dy>>1;position=dx/10'd12;glyph_offset=dx%10'd12;
   col=glyph_offset>>1;sub_x=dx[0];sub_y=dy[0];
  end
  if(x>=left && y>=top && row_full<8 && position<columns && position<16)begin
   row=row_full[2:0];ch=message >> ((15-position)*8);
   valid=ch!=32 && col<6;
  end
 end
endmodule
`default_nettype wire
