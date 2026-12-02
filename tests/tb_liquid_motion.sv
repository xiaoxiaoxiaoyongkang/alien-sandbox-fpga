`timescale 1ns/1ps
module tb_liquid_motion;
reg clk=0;always #5 clk=~clk;reg rst=1;
reg[9:0] x=0,y=0;reg[31:0] ticks=0;reg[3:0] material=0,mask=0;
reg[7:0] world[0:16639];integer f,xx,yy,row,col,n,fd;wire[11:0] rgb;wire hs,vs,de;
as_renderer dut(clk,rst,x,y,1'b1,1'b1,1'b1,1'b1,material,mask,4'd0,
 9'd40,8'd18,1'b1,7'd100,7'd100,7'd100,8'd0,4'd0,3'd0,3'd1,2'd0,7'd0,3'd0,ticks,rgb,hs,vs,de, 64'd0,64'd0);
function[3:0] at(input integer r,c);begin at=(r<0||r>=104||c<0||c>=160)?6:world[r*160+c][3:0];end endfunction
function[3:0] family(input[3:0] m);begin family=(m==1||m==2||m==6)?1:m;end endfunction
initial begin
 $readmemh("assets/world.hex",world);fd=$fopen("build/reports/liquid_motion.rgb12","w");
 repeat(4)@(negedge clk);rst=0;
 for(f=0;f<8;f=f+1)begin
  ticks=f*8;
  for(yy=384;yy<448;yy=yy+1)for(xx=256;xx<416;xx=xx+1)begin
   @(negedge clk);x=xx;y=yy;row=(yy-32)/4;col=xx/4;material=at(row,col);
   mask={family(at(row,col-1))==family(material),family(at(row+1,col))==family(material),family(at(row,col+1))==family(material),family(at(row-1,col))==family(material)};
   repeat(4)@(posedge clk);#1;
   if(^rgb===1'bx || {hs,vs,de}!==3'b111)$fatal(1,"liquid motion output invalid");
   $fwrite(fd,"%03x\n",rgb);
  end
 end
 $fclose(fd);$display("LIQUID_MOTION_PASS frames=8 pixels=81920 renderer_time_fixtures");$finish;
end
endmodule
