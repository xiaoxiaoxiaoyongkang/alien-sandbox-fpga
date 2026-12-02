`timescale 1ns/1ps
module tb_visual_frames;
 reg clk=0;always #5 clk=~clk;reg rst=1;
 wire[9:0] x,y;wire ide,ihs,ivs,vblank,frame_start;
 wire[11:0] rgb;wire hs,vs,de;
 reg[8:0] px=40;reg[7:0] py=18,ore=0;reg facing=1,ready=1;
 reg[6:0] o2=100,energy=100,health=100,notice=0;reg[3:0] fuel=0,initial_hurt;
 reg[2:0] tool=0,mode=0,pose=0;reg[1:0] aim=0;reg[31:0] ticks=0;
 reg[159:0] stats=0;reg[63:0] enemies=0;reg[3:0] material,mask,ore_mask;reg[7:0] world[0:16639];reg[329:0] states[0:20];
 integer row,col,f,case_id=-1,done=0,hx=-1000,vy=-1000,pixels=0,total=0,blank=0,fd,mf,sf,i;
 integer first=0,last=21;
 reg ph=1,pv=1,aligned=0,active=0;
 function[3:0] at(input integer r,c);begin at=(r<0||r>=104||c<0||c>=160)?6:world[r*160+c][3:0];end endfunction
 function[3:0] family(input[3:0] m);begin family=(m==1||m==2||m==6)?1:m;end endfunction
 function string name(input integer n);begin
  case(n)0:name="fixture_paused";1:name="fixture_failed";2:name="fixture_won";3:name="fixture_hurt";
   4:name="fixture_mined";5:name="fixture_spill";6:name="fixture_low";7:name="fixture_loading";8:name="fixture_relay";9:name="fixture_recovery";10:name="fixture_evac";11:name="fixture_dig";12:name="fixture_variant";13:name="fixture_badges";14:name="fixture_map_a";15:name="fixture_map_b";16:name="fixture_ship_cargo";17:name="fixture_refilled";18:name="fixture_crawlers";19:name="fixture_enemy_hit";default:name="fixture_lava_kill";endcase
 end endfunction
 as_video_timing timing(clk,rst,x,y,ide,ihs,ivs,vblank,frame_start);
 as_renderer dut(clk,rst,x,y,ide,ihs,ivs,ready,material,mask,ore_mask,
  px,py,facing,o2,energy,health,ore,fuel,tool,mode,aim,notice,pose,ticks,rgb,hs,vs,de, stats,enemies);
 always @*begin
  row=(y-32)/4;col=x/4;material=0;mask=0;ore_mask=0;
  if(y>=32 && y<448 && x<640)begin
   material=at(row,col);
   mask={family(at(row,col-1))==family(material),family(at(row+1,col))==family(material),family(at(row,col+1))==family(material),family(at(row-1,col))==family(material)};
   ore_mask={at(row,col-1)==2,at(row+1,col)==2,at(row,col+1)==2,at(row-1,col)==2};
  end
 end
 initial begin
  if(!$value$plusargs("FIRST=%d",first))first=0;
  if(!$value$plusargs("LAST=%d",last))last=21;
  if(first<0 || last>21 || first>=last)$fatal(1,"visual slice bounds");done=first;
  $readmemh("build/reports/visual_states.hex",states);$readmemh("assets/world.hex",world);
  repeat(5)@(negedge clk);rst=0;
  for(f=first;f<last;f=f+1)begin
   wait(x==0 && y==480);@(negedge clk);
   {px,py,facing,o2,energy,health,ore,fuel,tool,mode,aim,notice,pose,ticks,ready,initial_hurt,stats,enemies}=states[f];
   $readmemh($sformatf("build/reports/%s_world.hex",name(f)),world);
   dut.previous_health=health;dut.hurt_flash=initial_hurt;case_id=f;
   wait(done==f+1);
  end
  $display("VISUAL_FRAMES_PASS frames=%0d pixels=%0d blank=%0d controlled_game_and_flow_fixtures",last-first,total,blank);$finish;
 end
 always @(negedge clk)if(!rst)begin
  if(!ph && hs)hx=-48;else hx=hx+1;
  if(!pv && vs)begin vy=-33;aligned=1;end else if(aligned && hx==0)vy=vy+1;
  if(aligned && hx==0 && vy==0 && case_id>=0 && done==case_id)begin
   fd=$fopen($sformatf("build/reports/%s.rgb12",name(case_id)),"w");
   mf=$fopen($sformatf("build/reports/%s_world.hex",name(case_id)),"w");
   sf=$fopen($sformatf("build/reports/%s_state.json",name(case_id)),"w");
   for(i=0;i<16640;i=i+1)$fwrite(mf,"%02x\n",world[i]);$fclose(mf);
   $fwrite(sf,"{\"px\":%0d,\"py\":%0d,\"facing\":%0d,\"mode\":%0d,\"aim\":%0d,\"ticks\":%0d,\"notice\":%0d,\"health\":%0d,\"hurt\":%0d,\"oxygen\":%0d,\"energy\":%0d,\"ore\":%0d,\"fuel\":%0d,\"tool\":%0d,\"pose\":%0d,\"ready\":%0d,\"controlled_fixture\":true,\"run_stats\":%0d,\"enemies\":%0d}\n",px,py,facing,mode,aim,ticks,notice,health,dut.hurt_flash,o2,energy,ore,fuel,tool,pose,ready,stats,enemies);$fclose(sf);
   pixels=0;active=1;
  end
  if(aligned && hx>=0 && hx<640 && vy>=0 && vy<480)begin
   if(de!==1 || ^rgb===1'bx)$fatal(1,"visual fixture output alignment");
   if(active)begin
    $fwrite(fd,"%03x\n",rgb);pixels=pixels+1;total=total+1;
    if(hx==639 && vy==479)begin
     if(pixels!=307200)$fatal(1,"visual fixture missing pixels");
     $fclose(fd);active=0;done=case_id+1;
    end
   end
  end else if(aligned)begin if(de!==0 || rgb!==0)$fatal(1,"visual fixture blanking");blank=blank+1;end
  ph=hs;pv=vs;
 end
 initial begin #140000000;$fatal(1,"visual fixtures timeout");end
endmodule
