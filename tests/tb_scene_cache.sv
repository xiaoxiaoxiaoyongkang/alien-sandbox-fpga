`timescale 1ns/1ps
module tb_scene_cache;
 reg clk=0;always #5 clk=~clk;reg rst=1,initialized=0,front=0,editing=0;
 wire[9:0] x,y;wire de,hs,vs,vblank,frame_start;
 as_video_timing timing(clk,rst,x,y,de,hs,vs,vblank,frame_start);
 wire[14:0] addr;reg[7:0] q;wire[3:0] cell_type,mask,ore;wire ready;
 reg[7:0] model[0:16639];integer i,checked=0,frames=0,col,row;reg[3:0] c,n,e,s,w;
 as_scene_cache dut(clk,rst,x,y,initialized,front,editing,addr,q,cell_type,mask,ore,ready);
 always @(posedge clk)q<=model[addr];
 function[3:0] family;input[3:0] t;begin family=(t==1||t==2||t==6)?1:t;end endfunction
 function[3:0] at;input integer r,c;begin at=(r<0||r>=104||c<0||c>=160)?6:model[r*160+c];end endfunction
 always @(negedge clk)if(!rst)begin
  if(frame_start)frames=frames+1;
  if(frames>=2 && frames<=3 && y>=32 && y<448 && x<640)begin
   if(!ready)$fatal(1,"row cache not ready in active frame");
   row=(y-32)/4;col=x/4;c=at(row,col);n=at(row-1,col);e=at(row,col+1);s=at(row+1,col);w=at(row,col-1);
   if(cell_type!==c || mask!=={family(w)==family(c),family(s)==family(c),family(e)==family(c),family(n)==family(c)} ||
      ore!=={w==2,s==2,e==2,n==2})$fatal(1,"cache neighbourhood %0d,%0d got %d/%b",row,col,cell_type,mask);
   checked=checked+1;
  end
  if(frames==2 && x==0 && y==480)begin
   front=1;editing=1;for(i=0;i<16640;i=i+1)model[i]=(model[i]+3)%9;
  end
  if(frames==2 && x==24 && y==480)begin model[0]=5;editing=0;end
  if(frames==3 && x==700 && y==479)begin
   if(checked!=2*640*416)$fatal(1,"incomplete cache sweep");
   $display("SCENE_CACHE_PASS pixels=%0d all_rows boundary neighbour_masks front_change",checked);$finish;
  end
 end
 initial begin
  for(i=0;i<16640;i=i+1)model[i]=((i/160)/5+(i%160)/7)%9;
  repeat(5)@(negedge clk);rst=0;initialized=1;
 end
 initial begin #14000000;$fatal(1,"cache sweep timeout");end
endmodule
