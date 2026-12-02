`default_nettype none
// Native-pixel crawler, no texture RAM. Collision body is 8x10 logical pixels.
module as_enemy_sprite(input wire[9:0] x,y,input wire[63:0] actors,
 output reg valid,output reg[6:0] color);
 integer i,u,v,leg;reg[31:0] a;reg ink;reg[6:0] tone;
 always @*begin
  valid=0;color=0;a=0;u=0;v=0;leg=0;ink=0;tone=0;
  for(i=0;i<2;i=i+1)begin
   a=actors[i*32+:32];
   u=$signed({1'b0,x})-($signed({2'd0,a[8:0]})*2-4);
   v=$signed({1'b0,y})-($signed({3'd0,a[16:9]})*2+28);
   ink=0;tone=0;leg=a[20]?1:0;
   if(a[31] && u>=0 && u<24 && v>=0 && v<24)begin
    // Three pairs of legs, broad shell and a directional jaw/bright eyes.
    if(((v==9+leg || v==17-leg) && (u<6 || u>=18)) ||
       (v==13 && (u<5 || u>=19)))begin ink=1;tone=119;end
    if(u>=4 && u<20 && v>=5 && v<21)begin ink=1;tone=108;end
    if(u>=6 && u<18 && v>=6 && v<19)begin ink=1;tone=(v==10 || v==15)?7'd119:7'd126;end
    if(u>=9 && u<15 && v>=7 && v<18)begin ink=1;tone=95;end
    if(((a[19] && u>=16 && u<22) || (!a[19] && u>=2 && u<8)) && v>=9 && v<17)begin ink=1;tone=119;end
    if(((a[19] && u==19) || (!a[19] && u==4)) && (v==10 || v==14))begin ink=1;tone=127;end
    if(v==2 && u>=6 && u<18)begin ink=1;tone=(u<6+a[18:17]*4)?7'd123:7'd108;end
    if(!a[30])begin
     ink=((u==v || u+v==23) && u>=4 && u<20);tone=126;
    end else if(a[24:22]!=0 && a[22] && ink)tone=127;
    if(ink)begin valid=1;color=tone;end
   end
  end
 end
endmodule
`default_nettype wire
