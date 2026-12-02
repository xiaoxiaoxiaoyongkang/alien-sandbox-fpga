`timescale 1ns/1ps
// Production rule in a closed basin: equilibrium, mass and bounded transport.
module tb_physics_idle;
 reg[7:0] a,b,c,d,lm,rm,bl,br,ll,rl,lt,rt,ul,ur;reg bias;
 wire[7:0] oa,ob,oc,od;reg[7:0] grid[0:767],out_grid[0:767];
 integer x,y,i,n,phase=0,water,lava,moved,stable=0,checks=0,lo,hi,top;
 as_material dut(a,b,c,d,bias,oa,ob,oc,od,lm,rm,bl,br,ll,rl,lt,rt,ul,ur,(n%8<2));
 function[7:0] at(input integer r,c);begin at=(r<0||r>=24||c<0||c>=32)?6:grid[r*32+c];end endfunction
 task put(input integer r,c,input[7:0] v);begin if(r>=0&&r<24&&c>=0&&c<32)out_grid[r*32+c]=v;end endtask
 task advance;begin
  for(y=phase?-1:0;y<24;y=y+2)for(x=phase?-1:0;x<32;x=x+2)begin
   a=at(y,x);b=at(y,x+1);c=at(y+1,x);d=at(y+1,x+1);
   lm=at(y+1,x-1);rm=at(y+1,x+2);bl=at(y+2,x);br=at(y+2,x+1);ll=at(y+2,x-1);rl=at(y+2,x+2);
   lt=at(y,x-1);rt=at(y,x+2);ul=at(y-1,x);ur=at(y-1,x+1);bias=(x*7+y*3+n)%5<2;#1;
   put(y,x,oa);put(y,x+1,ob);put(y+1,x,oc);put(y+1,x+1,od);
  end
  water=0;lava=0;moved=0;
  for(i=0;i<768;i=i+1)begin
   if(^out_grid[i]===1'bx)$fatal(1,"fluid unknown");
   if(grid[i][3:0]!=out_grid[i][3:0])moved=moved+1;
   if(grid[i]==6 && out_grid[i]!=6)$fatal(1,"basin moved");
   // Every output grain must have a same-material source within one cell.
   if(out_grid[i][3:0]==4 || out_grid[i][3:0]==5)begin
    top=0;
    for(y=-1;y<=1;y=y+1)for(x=-1;x<=1;x=x+1)
     if((at(i/32+y,i%32+x)&15)==out_grid[i][3:0])top=1;
    if(!top)$fatal(1,"particle teleported step=%0d addr=%0d",n,i);
   end
  end
  for(i=0;i<768;i=i+1)begin grid[i]=out_grid[i];water=water+(grid[i][3:0]==4);lava=lava+(grid[i][3:0]==5);end
  if(water!=40 || lava!=40)$fatal(1,"closed basin mass water=%0d lava=%0d",water,lava);
  stable=moved==0?stable+1:0;phase=!phase;checks=checks+1;
 end endtask
 initial begin
  for(i=0;i<768;i=i+1)grid[i]=(i/32==22 || i%32==0 || i%32==16 || i%32==31)?6:0;
  for(y=4;y<14;y=y+1)for(x=4;x<8;x=x+1)begin grid[y*32+x]=4;grid[y*32+x+16]=5;end
  for(n=0;n<900;n=n+1)advance;
  $writememh("build/reports/idle_pool.hex",grid);
  if(stable<120)$fatal(1,"idle pool never reached equilibrium stable=%0d",stable);
  lo=24;hi=0;
  for(x=1;x<16;x=x+1)begin
   top=22;for(y=21;y>=0;y=y-1)if(grid[y*32+x][3:0]==4)top=y;
   if(top<lo)lo=top;if(top>hi)hi=top;
  end
  $writememh("build/reports/idle_pool.hex",grid);
  if(hi-lo>1)$fatal(1,"water did not balance pressure %0d..%0d",lo,hi);
  $display("PHYSICS_IDLE_PASS conserved_updates=%0d stable=%0d water_surface=%0d..%0d bounded_one_cell no_liquid_jitter",checks,stable,lo,hi);$finish;
 end
endmodule
