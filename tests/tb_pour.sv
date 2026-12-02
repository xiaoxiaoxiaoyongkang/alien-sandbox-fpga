`timescale 1ns/1ps
// Spatial fixtures drive the production combinational RTL rule, not a Python CA.
// Bank scheduling and real ROM are covered separately by world/seed_sand.
module tb_pour;
reg[7:0] a,b,c,d,lm,rm,bl,br,ll,rl;reg bias;reg[7:0] lt,rt,ul,ur;
wire[7:0] oa,ob,oc,od;
as_material dut(a,b,c,d,bias,oa,ob,oc,od,lm,rm,bl,br,ll,rl,lt,rt,ul,ur,1'b1);
reg[7:0] grid[0:3583],next_grid[0:3583];reg[15:0] rng=16'hace1;
integer grain,expected_grains=0;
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
 if(count!=expected_grains)$fatal(1,"granular mass at step %0d: %0d",n,count);
 mass_checks=mass_checks+1;stable=moved==0?stable+1:0;phase=!phase;
end endtask
initial begin
 for(y=0;y<56;y=y+1)for(x=0;x<64;x=x+1)grid[y*64+x]=(y>=50||x==0||x==63)?6:0;
 for(grain=0;grain<288;grain=grain+1)begin
  if(grid[7*64+32]!=0)$fatal(1,"pour inlet jammed");
  grid[7*64+32]=3;expected_grains=expected_grains+1;
  for(n=0;n<6;n=n+1)advance;
 end
 for(n=0;n<320;n=n+1)advance;
 if(stable<60)$fatal(1,"poured heap did not settle");
 minx=64;maxx=-1;miny=56;
 for(y=0;y<50;y=y+1)for(x=0;x<64;x=x+1)if(grid[y*64+x][3:0]==3)begin
  if(x<minx)minx=x;if(x>maxx)maxx=x;if(y<miny)miny=y;
 end
 if(maxx-minx+1<36 || 50-miny>16)$fatal(1,"poured heap too steep");
 $writememh("build/reports/poured_heap.hex",grid);
 $display("POUR_PASS grains=%0d width=%0d height=%0d stable=%0d conserved_updates=%0d",count,maxx-minx+1,50-miny,stable,mass_checks);$finish;
end
endmodule
