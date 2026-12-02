`timescale 1ns/1ps
// Spatial fixtures drive the production combinational RTL rule, not a Python CA.
// Bank scheduling and real ROM are covered separately by world/seed_sand.
module tb_granular;
reg[7:0] a,b,c,d,lm,rm,bl,br,ll,rl;reg bias;reg[7:0] lt,rt,ul,ur;
wire[7:0] oa,ob,oc,od;
as_material dut(a,b,c,d,bias,oa,ob,oc,od,lm,rm,bl,br,ll,rl,lt,rt,ul,ur,1'b1);
reg[7:0] grid[0:3583],next_grid[0:3583];reg[15:0] rng=16'hace1;
integer n,phase=0,x,y,i,count,top,minx,maxx,miny,moved,stable=0,fd,mass_checks=0;
function[7:0] at(input integer row,col);begin at=(row<0||row>=56||col<0||col>=64)?6:grid[row*64+col];end endfunction
task put(input integer row,col,input[7:0] v);begin if(row>=0&&row<56&&col>=0&&col<64)next_grid[row*64+col]=v;end endtask
task advance;begin
 for(y=phase?-1:0;y<56;y=y+2)for(x=phase?-1:0;x<64;x=x+2)begin
  a=at(y,x);b=at(y,x+1);c=at(y+1,x);d=at(y+1,x+1);bias=rng[0];
  lm=at(y+1,x-1);rm=at(y+1,x+2);bl=at(y+2,x);br=at(y+2,x+1);ll=at(y+2,x-1);rl=at(y+2,x+2);lt=at(y,x-1);rt=at(y,x+2);ul=at(y-1,x);ur=at(y-1,x+1);#1;
  put(y,x,oa);put(y,x+1,ob);put(y+1,x,oc);put(y+1,x+1,od);
  rng={rng[14:0],rng[15]^rng[13]^rng[12]^rng[10]};
 end
 moved=0;count=0;
 for(i=0;i<3584;i=i+1)begin
  if(^next_grid[i]===1'bx)$fatal(1,"unknown granular result");
  if(grid[i][3:0]!=next_grid[i][3:0])moved=moved+1;
  if((grid[i][3:0]==6 || grid[i][3:0]==1) && grid[i]!=next_grid[i])$fatal(1,"fixed rock moved");
  grid[i]=next_grid[i];if(grid[i][3:0]==3)count=count+1;
 end
 if(count!=288)$fatal(1,"granular mass at step %0d: %0d",n,count);
 mass_checks=mass_checks+1;stable=moved==0?stable+1:0;phase=!phase;
end endtask
initial begin
 // Fractional gravity starts slower than terminal fall; impacts dissipate speed.
 lt=6;rt=6;ul=6;ur=6;a=3;b=6;c=0;d=6;lm=6;rm=6;bl=6;br=6;ll=6;rl=6;bias=0;#1;
 if(oa[3:0]!=3 || oc!=0 || oa[7:6]!=1)$fatal(1,"resting grain did not accelerate");
 a=oa;#1;if(oa[3:0]!=3 || oa[7:6]!=2)$fatal(1,"second gravity state");
 a=oa;#1;if(oa!=0 || oc[3:0]!=3 || oc[7:6]!=3)$fatal(1,"gravity failed to release after accumulating displacement");
 a=8'hc3;#1;if(oa!=0 || oc[3:0]!=3)$fatal(1,"terminal grain failed immediate fall");
 a=8'hc3;c=1;#1;if(oa[7:6]!=2)$fatal(1,"impact speed not dissipated");
 a=3;b=0;c=3;d=3;rm=0;#1;if(oa!=0 || ob[3:0]!=3)$fatal(1,"steep surface did not yield");
 a=3;rm=3;#1;if(oa!=3 || ob!=0)$fatal(1,"static friction failed on mild surface");
 a=8'h93;#1;if(ob[3:0]!=3 || ob[7:6]!=1)$fatal(1,"moving friction failed");
 a=ob;#1;if(ob[7:6]!=0)$fatal(1,"rolling energy did not decay");
 a=ob;#1;if(oa!=3 || ob!=0)$fatal(1,"moving grain failed to stop");
 for(y=0;y<56;y=y+1)for(x=0;x<64;x=x+1)
  grid[y*64+x]=(y>=50||x==0||x==63)?6:(x>=26&&x<=37&&y>=26&&y<50)?3:0;
 $writememh("build/reports/granular_initial.hex",grid);
 for(n=0;n<600;n=n+1)advance;
 if(stable<60)$fatal(1,"granular pile did not settle: stable=%0d",stable);
 minx=64;maxx=-1;miny=56;
 for(y=0;y<50;y=y+1)for(x=0;x<64;x=x+1)if(grid[y*64+x][3:0]==3)begin
  if(x<minx)minx=x;if(x>maxx)maxx=x;if(y<miny)miny=y;
 end
 if(maxx-minx+1<36 || 50-miny>16)$fatal(1,"pile retains steep old staircase width=%0d height=%0d",maxx-minx+1,50-miny);
 $display("GRANULAR_PILE grains=%0d width=%0d height=%0d stable=%0d",count,maxx-minx+1,50-miny,stable);
 $writememh("build/reports/granular_settled.hex",grid);
 for(x=30;x<35;x=x+1)begin grid[50*64+x]=0;grid[51*64+x]=0;grid[52*64+x]=0;grid[53*64+x]=0;end
 for(n=0;n<160;n=n+1)advance;
 count=0;for(i=51*64;i<54*64;i=i+1)if(grid[i][3:0]==3)count=count+1;
 if(count<5)$fatal(1,"granular opening did not drain");
 $writememh("build/reports/granular_collapsed.hex",grid);
 $display("GRANULAR_PASS conserved_updates=%0d gravity_acceleration static_dynamic_friction roll_damping unsupported_collapse",mass_checks);$finish;
end
endmodule
