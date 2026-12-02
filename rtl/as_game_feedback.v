`default_nettype none
// Procedural feedback, no new bitmap/BRAM. Coordinates are native VGA pixels.
(* use_dsp="no" *) module as_game_feedback(
 input wire[9:0] x,y,input wire[8:0] px,input wire[7:0] py,
 input wire facing,input wire[1:0] aim,input wire[2:0] tool,mode,
 input wire[6:0] oxygen,input wire[3:0] fuel,input wire[31:0] ticks,
 input wire[159:0] stats,output reg valid,output reg[11:0] color
);
 reg signed[11:0] col,row,left,top,hx,hy,ax,ay,dx,dy;
 integer i,spread;
 always @*begin
  valid=0;color=0;col=0;row=0;left=0;top=0;dx=0;dy=0;spread=0;
  ax=$signed({2'd0,px,1'b0})+8;ay=$signed({3'd0,py,1'b0})+44;
  hx=$signed({4'd0,stats[126:119]})*4+2;hy=$signed({5'd0,stats[133:127]})*4+34;
  if(mode==1 && y>=32 && y<448)begin
   // The exact same cell origin and 3x4 geometry as the game edit port.
   if(aim==0)begin col=($signed({3'd0,px})+(facing?12'sd8:-12'sd6))>>>1;row=($signed({4'd0,py})+((tool==0)?12'sd0:12'sd6))>>>1;end
   else begin col=(($signed({3'd0,px})+4)>>>1)-1;row=(aim==2)?(($signed({4'd0,py})+14)>>>1):(($signed({4'd0,py})>>>1)-4);end
   left=col*4;top=row*4+32;
   if($signed({2'd0,x})>=left && $signed({2'd0,x})<left+12 && $signed({2'd0,y})>=top && $signed({2'd0,y})<top+16 &&
      ($signed({2'd0,x})==left || $signed({2'd0,x})==left+11 || $signed({2'd0,y})==top || $signed({2'd0,y})==top+15))begin valid=1;color=12'h9cd;end
   if(stats[118:116]!=0 && stats[134])begin
    // Two-to-three logic ticks of beam, six deterministic debris particles.
    if(stats[148:146]==0 && ((stats[145:144]==0 && y>=ay-1 && y<=ay+1 && ((x>=ax && x<=hx)||(x<=ax && x>=hx))) ||
       (stats[145:144]!=0 && x>=ax-1 && x<=ax+1 && ((y>=ay && y<=hy)||(y<=ay && y>=hy)))))begin valid=1;color=12'hfe9;end
    if(stats[118:116]==3 && x/4==stats[126:119] && (y-32)/4==stats[133:127])begin valid=1;color=12'hfff;end
    spread=4-stats[118:116];
    for(i=0;i<6;i=i+1)begin
     dx=hx+((i%3)-1)*(spread+2);dy=hy-(i/3+1)*spread+(spread*spread)/2;
     if($signed({2'd0,x})==dx && $signed({2'd0,y})>=dy && $signed({2'd0,y})<=dy+1)begin valid=1;color=(i[0])?12'h9ef:12'hfd8;end
    end
   end
   // Visible fault marks over both supported arches, then falling head grains.
   left=stats[72]?12'sd468:12'sd260;top=stats[72]?12'sd188:12'sd292;
   if(x>=left && x<left+48 && y>=top && y<top+4 && ((x+y)%9==0))begin valid=1;color=12'hfd8;end
   if(stats[135] && ticks[3] && x>=ax-1 && x<=ax+1 &&
      ((y>=ay-34 && y<=ay-28) || y==ay-24))begin valid=1;color=12'hfd8;end
   if(fuel==4 && ticks[3] && x>=ax+(facing?-12:6) && x<ax+(facing?-8:10) && y>=ay-5 && y<ay+1)begin valid=1;color=12'hfe9;end
   if(stats[53] && x>=314 && x<326 && y>=214 && y<226 && (x==314 || x==325 || y==214 || y==225))begin valid=1;color=ticks[3]?12'h7fa:12'h275;end
   if(stats[7:4]>=8 && x>=548 && x<560 && y>=402 && y<414 && ((x==548 || x==559)||(y==402 || y==413)))begin valid=1;color=ticks[3]?12'h7fa:12'hfff;end
   // A pressure-line forecast; collision/damage use the actual world cells.
   if(stats[64] && y==32+{stats[142:136],2'b00} && ticks[3] && x[3:0]<8)begin valid=1;color=12'hf63;end
   if((stats[64] && ticks[3]) || (oxygen<=20 && ticks[3:0]<3))begin
    if(x<3 || x>=637 || y<35 || y>=445)begin valid=1;color=12'hf33;end
   end
   // A's added ladder; B's complete layout is drawn by level_geometry.
   if(!stats[72] && x>=436 && x<=448 && y>=220 && y<312 && (x==436 || x==448 || y[2:0]==0))begin valid=1;color=12'h9ab;end
  end
 end
endmodule
`default_nettype wire
