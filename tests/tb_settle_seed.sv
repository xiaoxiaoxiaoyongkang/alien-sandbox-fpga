`timescale 1ns/1ps
module tb_settle_seed;
reg[7:0] a,b,c,d,lm,rm,bl,br,ll,rl;reg bias;reg[7:0] lt,rt,ul,ur;
wire[7:0] oa,ob,oc,od;
as_material dut(a,b,c,d,bias,oa,ob,oc,od,lm,rm,bl,br,ll,rl,lt,rt,ul,ur,1'b1);
reg[7:0] grid[0:16639],next_grid[0:16639];reg[15:0] rng=16'hace1;
integer n,phase=0,x,y,i,count,moved,stable=0;
function[7:0] at(input integer row,col);reg[7:0] v;begin
 v=(row<0||row>=104||col<0||col>=160)?6:grid[row*160+col];
 at=(v[3:0]==0 || v[3:0]==3)?v:8'd6;
end endfunction
task put(input integer row,col,input[7:0] v);begin
 if(row>=0&&row<104&&col>=0&&col<160 && (grid[row*160+col][3:0]==0||grid[row*160+col][3:0]==3))next_grid[row*160+col]=v;
end endtask
initial begin
 $readmemh("build/reports/settle_input.hex",grid);
 for(n=0;n<600 && stable<24;n=n+1)begin
  for(i=0;i<16640;i=i+1)next_grid[i]=grid[i];
  for(y=phase?-1:0;y<104;y=y+2)for(x=phase?-1:0;x<160;x=x+2)begin
   a=at(y,x);b=at(y,x+1);c=at(y+1,x);d=at(y+1,x+1);bias=rng[0];
   if(a[3:0]==3||b[3:0]==3||c[3:0]==3||d[3:0]==3)begin
    lm=at(y+1,x-1);rm=at(y+1,x+2);bl=at(y+2,x);br=at(y+2,x+1);ll=at(y+2,x-1);rl=at(y+2,x+2);lt=at(y,x-1);rt=at(y,x+2);ul=at(y-1,x);ur=at(y-1,x+1);#1;
    put(y,x,oa);put(y,x+1,ob);put(y+1,x,oc);put(y+1,x+1,od);
   end
   rng={rng[14:0],rng[15]^rng[13]^rng[12]^rng[10]};
  end
  moved=0;count=0;
  for(i=0;i<16640;i=i+1)begin if(grid[i]!=next_grid[i])moved=moved+1;grid[i]=next_grid[i];if(grid[i][3:0]==3)count=count+1;end
  if(count!=412)$fatal(1,"seed lost sand");
  stable=moved==0?stable+1:0;phase=!phase;
 end
 if(stable<24)$fatal(1,"seed did not settle");
 $writememh("build/reports/settled_seed.hex",grid);
 $display("SETTLE_SEED_PASS grains=%0d updates=%0d stable=%0d",count,n,stable);$finish;
end
endmodule
