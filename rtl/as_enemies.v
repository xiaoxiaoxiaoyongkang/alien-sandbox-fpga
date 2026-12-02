`default_nettype none
// Two bounded cave crawlers. All decisions read the actual material RAM.
// Read-only AI port; staged state commits atomically, pause cancels a round.
(* use_dsp="no" *) module as_enemies(
 input wire clk,rst,new_campaign,start,enable,level,
 input wire[3:0] bank,input wire[8:0] px,input wire[7:0] py,
 input wire[31:0] shot,output reg[14:0] mem_addr,input wire[7:0] mem_q,
 output reg busy,done,output wire hero_hit,attack_charge,spawn_event,kill_event,
 output wire[1:0] alive,output reg[2:0] kills,output wire[63:0] actors,
 output reg[15:0] last_cycles
);
 localparam IDLE=0,REQUEST=1,CAPTURE=2,DECIDE=3,COMMIT=4;
 reg[2:0] state,phase;reg idx;reg[5:0] query;
 reg spawned,nspawned,n_hit,n_charge;
 reg[2:0] nkills;reg move_now,slow_now;
 reg[8:0] x[0:1],nx[0:1];reg[7:0] y[0:1],ny[0:1];
 reg[1:0] hp[0:1],nhp[0:1],anim[0:1],nanim[0:1];
 reg dir[0:1],ndir[0:1];reg[2:0] flash[0:1],nflash[0:1];
 reg lava,fire,wet,buried,grounded,wall,edge_ground;
 reg[15:0] cycles;integer i;
 reg signed[10:0] sx,sy;reg valid;reg[2:0] col,row;
 wire solid=mem_q[3:0]==1 || mem_q[3:0]==2 || mem_q[3:0]==3 || mem_q[3:0]==6 || mem_q[3:0]==9;
 wire[9:0] dx=(px>nx[idx])?{1'b0,px}-{1'b0,nx[idx]}:{1'b0,nx[idx]}-{1'b0,px};
 wire[8:0] hero_mid_y={1'b0,py}+9'd4;
 wire[8:0] dy=(hero_mid_y>{1'b0,ny[idx]})?hero_mid_y-{1'b0,ny[idx]}:{1'b0,ny[idx]}-hero_mid_y;
 wire chase=dx<=56 && dy<=20;
 wire rightward=chase?(px>=nx[idx]):ndir[idx];
 wire hero_safe=(px<76 && py<50) || (bank>=2 && px>=144 && px<=176 && py>=74 && py<=100);
 wire touches_hero=({1'b0,nx[idx]}<{1'b0,px}+10'd8 && {1'b0,nx[idx]}+10'd8>{1'b0,px} &&
                  {1'b0,ny[idx]}<{1'b0,py}+9'd14 && {1'b0,ny[idx]}+9'd10>{1'b0,py});
 reg signed[10:0] bx,by;
 wire[8:0] shot_x=shot[17:9];wire[7:0] shot_y=shot[25:18];
 wire[1:0] shot_aim=shot[8:7];
 wire drill=shot[0] && shot[2] && shot[6:4]==0 &&
   $signed({2'd0,nx[idx]})<bx+6 && $signed({2'd0,nx[idx]})+8>bx &&
   $signed({3'd0,ny[idx]})<by+8 && $signed({3'd0,ny[idx]})+10>by;
 reg[1:0] result_hp;reg drilled;
 wire signed[10:0] next_x=$signed({2'd0,nx[idx]})+(rightward?11'sd1:-11'sd1);
 wire sanctuary=(next_x<76 && ny[idx]<50) ||
   (next_x<184 && next_x+8>136 && ny[idx]<110 && {1'b0,ny[idx]}+9'd10>66);
 assign alive={spawned && hp[1]!=0,spawned && hp[0]!=0};
 assign hero_hit=(state==COMMIT && enable && n_hit);
 assign attack_charge=(state==COMMIT && enable && n_charge);
 assign spawn_event=(state==COMMIT && enable && nspawned && !spawned);
 assign kill_event=(state==COMMIT && enable && nkills>kills);
 genvar g;generate for(g=0;g<2;g=g+1)begin:packed_actors
  assign actors[g*32+:32]={spawned && (hp[g]!=0 || flash[g]!=0),spawned && hp[g]!=0,5'd0,
                         flash[g],anim[g],dir[g],hp[g],y[g],x[g]};
 end endgenerate
 always @*begin
  if(shot_aim==0)begin
   bx=($signed({2'd0,shot_x})+(shot[3]?11'sd8:-11'sd6))>>>1;bx=bx<<<1;
   by=$signed({3'd0,shot_y})>>>1;by=by<<<1;
  end else begin
   bx=((($signed({2'd0,shot_x})+4)>>>1)-1)<<<1;
   by=(shot_aim==2)?(($signed({3'd0,shot_y})+14)>>>1):(($signed({3'd0,shot_y})>>>1)-4);by=by<<<1;
  end
  result_hp=nhp[idx];drilled=0;
  if(lava || buried)result_hp=0;
  else if(fire && slow_now && result_hp!=0)result_hp=result_hp-1'b1;
  if(result_hp!=0 && drill)begin result_hp=result_hp-1'b1;drilled=1;end
  sx=$signed({2'd0,nx[idx]});sy=$signed({3'd0,ny[idx]});col=0;row=0;
  if(query<30)begin
   col=query%5;row=query/5;
   sx=sx+((col==4)?7:col*2);sy=sy+((row==5)?9:row*2);
  end else if(query<35)begin
   col=query-30;sx=sx+((col==4)?7:col*2);sy=sy+10;
  end else if(query<41)begin
   row=query-35;sx=sx+(rightward?8:-1);sy=sy+((row==5)?9:row*2);
  end else begin sx=sx+(rightward?8:-1);sy=sy+10;end
  sx=sx>>>1;sy=sy>>>1;valid=sx>=0 && sx<160 && sy>=0 && sy<104;
  mem_addr=valid?((sy<<7)+(sy<<5)+sx):15'd0;
 end
 always @(posedge clk)begin
  if(rst || new_campaign)begin
   state<=IDLE;busy<=0;done<=0;spawned<=0;nspawned<=0;kills<=0;nkills<=0;idx<=0;query<=0;phase<=0;
   cycles<=0;last_cycles<=0;n_hit<=0;n_charge<=0;move_now<=0;slow_now<=0;
   lava<=0;fire<=0;wet<=0;buried<=0;grounded<=0;wall<=0;edge_ground<=0;
   for(i=0;i<2;i=i+1)begin x[i]<=0;y[i]<=0;hp[i]<=0;dir[i]<=0;anim[i]<=0;flash[i]<=0;nx[i]<=0;ny[i]<=0;nhp[i]<=0;ndir[i]<=0;nanim[i]<=0;nflash[i]<=0;end
  end else begin
   done<=0;
   if(busy)cycles<=cycles+1'b1;
   if(!enable)begin state<=IDLE;busy<=0;end
   else case(state)
    IDLE:if(start)begin
     if(bank<4)begin done<=1;last_cycles<=1;end
     else begin
      busy<=1;cycles<=0;idx<=0;query<=0;nkills<=kills;nspawned<=1;n_hit<=0;n_charge<=0;
      move_now<=phase==0 || phase==3;slow_now<=phase==0;phase<=phase==5?0:phase+1'b1;
      lava<=0;fire<=0;wet<=0;buried<=0;grounded<=0;wall<=0;edge_ground<=0;
      for(i=0;i<2;i=i+1)begin
       nx[i]<=spawned?x[i]:(i==0?(level?9'd96:9'd252):(level?9'd264:9'd166));
       ny[i]<=spawned?y[i]:(i==0?8'd128:(level?8'd90:8'd150));
       nhp[i]<=spawned?hp[i]:2'd3;ndir[i]<=spawned?dir[i]:i[0];nanim[i]<=anim[i];
       nflash[i]<=(flash[i]==0)?0:flash[i]-1'b1;
      end
      state<=REQUEST;
     end
    end
    REQUEST:state<=CAPTURE;
    CAPTURE:begin
     if(query<30)begin
      if(valid && mem_q[3:0]==5)lava<=1;
      if(valid && mem_q[3:0]==7)fire<=1;
      if(valid && mem_q[3:0]==4)wet<=1;
      if(valid && solid && col>=1 && col<=3 && row>=1 && row<=4)buried<=1;
     end else if(query<35)begin if(!valid || solid)grounded<=1;end
     else if(query<41)begin if(!valid || solid || mem_q[3:0]==5)wall<=1;end
     else edge_ground<=!valid || solid;
     if(query==41)state<=DECIDE;
     else begin query<=query+1'b1;state<=REQUEST;end
    end
    DECIDE:begin
     if(nhp[idx]!=0)begin
      nhp[idx]<=result_hp;
      if(result_hp==0)begin if(nkills!=7)nkills<=nkills+1'b1;nflash[idx]<=6;end
      else begin
       if(drilled)begin nflash[idx]<=3;if(!shot[1])n_charge<=1;end
       if(!hero_safe && touches_hero)n_hit<=1;
       if(!grounded && ny[idx]<194)begin ny[idx]<=ny[idx]+1'b1;nanim[idx]<=nanim[idx]+1'b1;end
       else if((wet?slow_now:move_now) && !wall && !sanctuary && next_x>=2 && next_x<=310 && (chase || edge_ground))begin
        nx[idx]<=next_x[8:0];ndir[idx]<=rightward;nanim[idx]<=nanim[idx]+1'b1;
       end else if(wall || !edge_ground)begin if(!chase)ndir[idx]<=!rightward;end
       else ndir[idx]<=rightward;
      end
      if(drilled && !shot[1])n_charge<=1;
     end
     if(!idx)begin
      idx<=1;query<=0;lava<=0;fire<=0;wet<=0;buried<=0;grounded<=0;wall<=0;edge_ground<=0;state<=REQUEST;
     end else state<=COMMIT;
    end
    COMMIT:begin
     for(i=0;i<2;i=i+1)begin x[i]<=nx[i];y[i]<=ny[i];hp[i]<=nhp[i];dir[i]<=ndir[i];anim[i]<=nanim[i];flash[i]<=nflash[i];end
     kills<=nkills;spawned<=nspawned;last_cycles<=cycles+1'b1;busy<=0;done<=1;state<=IDLE;
    end
    default:begin state<=IDLE;busy<=0;end
   endcase
  end
 end
endmodule
`default_nettype wire
