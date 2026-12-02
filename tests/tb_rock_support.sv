`timescale 1ns/1ps
module tb_rock_support;
 reg[7:0] a,b,c,d,lm,rm,bl,br,ll,rl,lt,rt,ul,ur;reg bias=0;
 wire[7:0] oa,ob,oc,od;reg[7:0] grid[0:767],out_grid[0:767];
 integer x,y,i,n,phase=0,rocks,moved,stable,checks=0,drop=0;
 as_material dut(a,b,c,d,bias,oa,ob,oc,od,lm,rm,bl,br,ll,rl,lt,rt,ul,ur,1'b1);
 function[7:0] at(input integer r,c);begin at=(r<0||r>=24||c<0||c>=32)?6:grid[r*32+c];end endfunction
 task put(input integer r,c,input[7:0] v);begin if(r>=0&&r<24&&c>=0&&c<32)out_grid[r*32+c]=v;end endtask
 task advance;begin
  for(y=phase?-1:0;y<24;y=y+2)for(x=phase?-1:0;x<32;x=x+2)begin
   a=at(y,x);b=at(y,x+1);c=at(y+1,x);d=at(y+1,x+1);
   lm=at(y+1,x-1);rm=at(y+1,x+2);bl=at(y+2,x);br=at(y+2,x+1);ll=at(y+2,x-1);rl=at(y+2,x+2);
   lt=at(y,x-1);rt=at(y,x+2);ul=at(y-1,x);ur=at(y-1,x+1);bias=(x+y+n)%3==0;#1;
   put(y,x,oa);put(y,x+1,ob);put(y+1,x,oc);put(y+1,x+1,od);
  end
  rocks=0;moved=0;
  for(i=0;i<768;i=i+1)begin
   if(^out_grid[i]===1'bx)$fatal(1,"support unknown");
   if(grid[i][3:0]!=out_grid[i][3:0])moved=moved+1;
   if(grid[i]==6 && out_grid[i]!=6)$fatal(1,"bedrock moved");
   if(grid[i]==8'hf1 && out_grid[i]!=8'hf1)$fatal(1,"natural anchor moved");
   grid[i]=out_grid[i];if(grid[i][3:0]==1)rocks=rocks+1;
  end
  stable=moved==0?stable+1:0;phase=!phase;
 end endtask
 initial begin
  for(i=0;i<768;i=i+1)grid[i]=(i/32==22 || i%32==0 || i%32==31)?6:0;
  grid[8*32+12]=8'hf1;for(x=13;x<19;x=x+1)grid[8*32+x]=8'he1;
  stable=0;for(n=0;n<100;n=n+1)advance;
  if(rocks!=7 || stable<30)$fatal(1,"supported beam changed");checks=checks+1;
  // Anchor is diggable: deleting it must eventually release every ordinary cell.
  grid[8*32+12]=0;for(n=0;n<150;n=n+1)advance;
  for(i=0;i<768;i=i+1)if(grid[i][3:0]==1)begin if(i/32<21)$fatal(1,"floating rock support cycle");drop=drop+1;end
  if(rocks!=6 || drop!=6 || stable<30)$fatal(1,"falling beam lost mass");checks=checks+1;
  // Isolated player/cooled stone cannot acquire a permanent cave anchor.
  grid[4*32+24]=8'he1;for(n=0;n<150;n=n+1)advance;
  if(grid[21*32+24][3:0]!=1 || grid[21*32+24][7:4]==15 || rocks!=7)$fatal(1,"new stone anchored in air");checks=checks+1;
  $display("ROCK_SUPPORT_PASS checks=%0d supported_beam dig_anchor gravity mass no_tool_anchor",checks);$finish;
 end
endmodule
